"""V2 bounded 2022-24 source qualification and causal feature freeze; no 2025 reads."""
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from forecast_data import KEY,DATE,PRICE,FEATURES,HORIZONS,prepare
from qualified_preflight import MEMBERS,COLUMNS,bytes_for,immutable,digest,load_rows
ROOT=Path(__file__).resolve().parents[1]
STATES=('Maharashtra','Madhya Pradesh','Rajasthan','Gujarat','Uttar Pradesh')
COMMODITIES=('Wheat','Maize','Soyabean','Rice')
YEARS=(2022,2023,2024)
PRICES=['Min_Price','Max_Price',PRICE]; RAW=KEY+[DATE]+PRICES
EXTRA=['lag8','median4','median12','std4','std12','momentum4','pct4','availability12','last_reporting_days']
CAT=['series_id','State','Commodity']
MAX_SERIES=250

def series_id(row): return hashlib.sha256(json.dumps(list(row),ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def read_filtered(path,year,mapping=None):
    # Only projected source columns and predeclared commodity/state predicate. No 2025 access in selection.
    rows=pq.read_table(path,columns=RAW,filters=[('State','in',list(STATES)),('Commodity','in',list(COMMODITIES))]).to_pandas()
    rows[DATE]=pd.to_datetime(rows[DATE]).dt.normalize(); assert rows[DATE].dt.year.eq(year).all()
    for k in KEY: rows[k]=rows[k].astype('string')
    for k in PRICES: rows[k]=pd.to_numeric(rows[k],errors='raise').astype(float)
    if mapping is not None: rows=rows.merge(mapping[KEY],on=KEY,validate='many_to_one')
    return rows

def counts(frame): return frame.groupby(RAW,dropna=False,sort=False).size().rename('n').reset_index()

def parity(upstream,mirror):
    """Multiset comparison. Only residual upstream zero bounds -> mirror null allowed."""
    a=counts(upstream); b=counts(mirror); joint=a.merge(b,on=RAW,how='outer',suffixes=('_u','_m')); joint[['n_u','n_m']]=joint[['n_u','n_m']].fillna(0).astype(int)
    exact=int(joint[['n_u','n_m']].min(axis=1).sum()); diff=joint.n_u-joint.n_m
    left=joint.loc[diff.gt(0),RAW].copy(); left['n']=diff[diff.gt(0)].to_numpy(); right=joint.loc[diff.lt(0),RAW].copy(); right['n']=-diff[diff.lt(0)].to_numpy()
    for k in PRICES[:2]: left[k]=left[k].mask(left[k].eq(0))
    left=left.groupby(RAW,dropna=False,sort=False).n.sum().reset_index(); right=right.groupby(RAW,dropna=False,sort=False).n.sum().reset_index()
    r=left.merge(right,on=RAW,how='outer',suffixes=('_u','_m')); r[['n_u','n_m']]=r[['n_u','n_m']].fillna(0).astype(int); r['difference']=(r.n_u-r.n_m).abs()
    mismatch=r.loc[r.difference.gt(0),KEY].drop_duplicates()
    return mismatch,{'upstream_rows':len(upstream),'mirror_rows':len(mirror),'exact':exact,'normalized_pairs':int(r[['n_u','n_m']].min(axis=1).sum()),'unexplained_records':int(r.difference.sum()),'mismatching_series':len(mismatch)}

def clean(rows):
    keys=rows[KEY+[DATE]].notna().all(axis=1)&~rows[KEY].eq('').any(axis=1)
    good=rows.loc[keys].drop_duplicates(RAW).copy(); conflict=good.duplicated(KEY+[DATE],keep=False)
    valid=np.isfinite(good[PRICES]).all(axis=1)&good[PRICE].gt(0)&good.Min_Price.ge(0)&good.Min_Price.le(good[PRICE])&good[PRICE].le(good.Max_Price)
    audit={'missing_identity':int((~keys).sum()),'exact_duplicates':int(keys.sum()-len(good)),'conflicting_unique_rows':int(conflict.sum()),'invalid_bounds_or_prices':int((~valid).sum()),'usable_rows':int((~conflict&valid).sum())}
    good=good.loc[~conflict&valid].copy();good['week']=good[DATE].dt.to_period('W-SUN').dt.end_time.dt.normalize()
    return good,audit

def weekly_table(daily,mapping,end='2024-12-29'):
    cleaned,_=clean(daily); cleaned=cleaned.merge(mapping[KEY+['series_id']],on=KEY,validate='many_to_one'); w=cleaned.groupby(['series_id','week'])[PRICE].agg(['median','count']).reset_index(); w.loc[w['count']<3,'median']=np.nan
    idx=pd.MultiIndex.from_product([mapping.series_id,pd.date_range('2022-01-02',end,freq='W-SUN')],names=['series_id','week']); return w.set_index(['series_id','week']).reindex(idx).reset_index()

def rolling_sample_std(values, window, min_periods):
    """Preserve sample std (ddof=1); constant valid windows have exact zero variance."""
    rolling=values.rolling(window,min_periods=min_periods)
    std=rolling.std(ddof=1)
    constant=rolling.min().eq(rolling.max()) & rolling.count().ge(max(min_periods,2))
    return std.mask(constant,0.0)


def augment(frame,weekly,mapping):
    parts=[]
    for sid,g in weekly.groupby('series_id',sort=False):
        s=g.set_index('week')['median']; p=s.shift(1); counts=g.set_index('week')['count']; f=pd.DataFrame({'lag8':s.shift(8),'median4':p.rolling(4,min_periods=4).median(),'median12':p.rolling(12,min_periods=10).median(),'std4':rolling_sample_std(p,4,4),'std12':rolling_sample_std(p,12,10),'momentum4':p-s.shift(5),'pct4':p/s.shift(5)-1,'availability12':p.rolling(12,min_periods=1).count()/12,'last_reporting_days':counts.shift(1)})
        f['series_id']=sid;f['origin']=f.index;parts.append(f.reset_index(drop=True))
    return frame.merge(pd.concat(parts,ignore_index=True),on=['series_id','origin'],validate='many_to_one').merge(mapping[['series_id','State','Commodity','v1_cohort']],on='series_id',validate='many_to_one')

def build_features(daily,mapping,end='2024-12-29'):
    frame,eligible,audit=prepare(daily,mapping)
    weekly=weekly_table(daily,mapping,end=end)
    frame=augment(frame,weekly,mapping)
    return frame,eligible,weekly,audit

def choose_mapping(candidates,base,train_frame):
    # Score only training sample support (all horizons), retain original V1 IDs.
    support=train_frame.groupby('series_id').size().rename('train_samples'); ranked=candidates.merge(support,on='series_id',how='inner'); ranked=ranked.loc[~ranked.series_id.isin(base.series_id)]
    queues=[g.sort_values(['train_samples','series_id'],ascending=[False,True]).series_id.tolist() for _,g in ranked.groupby(['State','Commodity'],sort=True)]
    picks=list(base.series_id)
    while len(picks)<MAX_SERIES and any(queues):
        for q in queues:
            if q and len(picks)<MAX_SERIES:picks.append(q.pop(0))
    mapping=candidates.loc[candidates.series_id.isin(picks)].copy().sort_values('series_id').reset_index(drop=True); mapping['v1_cohort']=mapping.series_id.isin(base.series_id)
    assert set(base.series_id)<=set(mapping.series_id);return mapping

def run(root=ROOT):
    raw=root/'data/raw'; evidence=raw/'source-review-20261227'; mirror_dir=raw/'hf-62ad5b4'; base_dir=root/'data/prepared/qualified_selection'; out=root/'data/prepared/expanded_v2'
    v1=pd.read_csv(base_dir/'approved_series.csv',dtype=str); v1frame=pd.read_csv(base_dir/'features.csv',parse_dates=['origin','target_week']); meta=json.loads((evidence/'kaggle_metadata.json').read_text()); prior=json.loads((root/'reports/source_parity.json').read_text()); manifest=json.loads((root/'source_manifest.json').read_text())
    assert meta['currentVersionNumber']==134 and 'INR per quintal' in meta['description'] and 'Government Open Data License - India' in meta['description'] and digest(evidence/'kaggle_metadata.json')==prior['metadata_sha256']
    parts=[];bad=[]; audit=[]
    for year in YEARS:
        mp=mirror_dir/f'mandi_daily_{year}.parquet'; up=evidence/f'kaggle_v134_{year}.download'; expected=next(x for x in prior['years'] if x['year']==year)
        assert digest(mp)==manifest['files'][mp.name]['sha256'] and digest(up)==expected['upstream_sha256']
        mirror=read_filtered(mp,year); upstream=read_filtered(up,year); mismatch,r=parity(upstream,mirror); bad.append(mismatch); parts.append(mirror); r.update(year=year,mirror_sha256=digest(mp),upstream_sha256=digest(up)); audit.append(r); print('source parity',year,r,flush=True)
    daily=pd.concat(parts,ignore_index=True); bad_keys=pd.concat(bad).drop_duplicates(); clean_rows,qa=clean(daily); print('filtered quality',qa,flush=True)
    train=clean_rows.loc[clean_rows[DATE].dt.year.le(2023)]; cadence=train.groupby(KEY+['week'],sort=False).size().rename('days').reset_index(); cadence=cadence.loc[cadence.days.ge(3)].groupby(KEY,sort=False).size().rename('training_weeks').reset_index(); potential=cadence.loc[cadence.training_weeks.ge(79),KEY].copy()
    potential=potential.merge(bad_keys.assign(mismatch=True),how='left',on=KEY); potential=potential.loc[potential.mismatch.isna(),KEY]; potential['series_id']=potential[KEY].apply(series_id,axis=1); potential['unit']='INR/quintal'
    assert set(v1.series_id)<=set(potential.series_id),'V1 parity/coverage regression'
    # Only training period for support/ranking. Validation price values are never used for eligibility ranking.
    fit_source=daily.loc[daily[DATE].dt.year.le(2023)].merge(potential[KEY],on=KEY,validate='many_to_one'); preliminary,eligible,_=prepare(fit_source,potential); mapping=choose_mapping(potential.loc[potential.series_id.isin(eligible.series_id)],v1,preliminary.loc[preliminary.split.eq('train')]); selected=daily.merge(mapping[KEY],on=KEY,validate='many_to_one').sort_values(RAW,na_position='last').reset_index(drop=True)
    frame,actual,weekly,selected_qa=build_features(selected,mapping); assert set(frame.split)=={'train','validation'} and frame.target_week.dt.year.le(2024).all()
    old=frame.loc[frame.v1_cohort].reset_index(drop=True); assert old[MEMBERS].equals(v1frame[MEMBERS]); np.testing.assert_allclose(old[COLUMNS[len(MEMBERS):]],v1frame[COLUMNS[len(MEMBERS):]],rtol=1e-9,atol=1e-8)
    # No validation-based changes to mapping even if some series have no validation observations.
    coverage=[{'horizon':int(h),'split':s,'rows':len(g),'series':g.series_id.nunique(),'v1_rows':int(g.v1_cohort.sum())} for (h,s),g in frame.groupby(['horizon','split'])]
    accepted,_=clean(selected); med=accepted.loc[accepted[DATE].dt.year.le(2023)].groupby(KEY)[PRICE].median().rename('train_median').reset_index(); diagnostic=accepted.merge(med,on=KEY,validate='many_to_one'); ratio=diagnostic[PRICE]/diagnostic.train_median; diagnostic['extreme_ratio']=ratio.lt(.1)|ratio.gt(10)
    anomalies=[{'year':int(y),'rows':len(g),'outside_0_1_to_10x_training_median':int(g.extreme_ratio.sum())} for y,g in diagnostic.groupby(diagnostic[DATE].dt.year)]
    stats={'scope':'2022-24 compiler mirror parity only; no direct government row verification; private research only','unit':'INR/quintal from original v134 metadata; grains/oilseeds cohort, no physical price verification','candidate_states':list(STATES),'candidate_commodities':list(COMMODITIES),'actual_states':sorted(mapping.State.unique().tolist()),'actual_commodities':sorted(mapping.Commodity.unique().tolist()),'source_parity_years':audit,'source_quality':qa,'candidate_series_after_training_cadence_and_parity':len(potential),'eligible_training_series':len(eligible),'selected_series':len(mapping),'selected_distinct_markets':int(mapping[['State','District','Market']].drop_duplicates().shape[0]),'selected_distinct_series_by_state_commodity':[{ 'state':s,'commodity':c,'series':len(g)} for (s,c),g in mapping.groupby(['State','Commodity'])],'selected_daily_rows':len(selected),'selected_quality':selected_qa,'price_ratio_diagnostic_not_exclusion':anomalies,'coverage':coverage,'weeks_missing_or_below_3_days':int(weekly['median'].isna().sum()),'weekly_slots':len(weekly),'selected_unvalidated_series':len(set(mapping.series_id)-set(frame.loc[frame.split.eq('validation'),'series_id'])),'v1_exact_membership_and_feature_parity':True,'excluded_unexplained_parity_series':len(bad_keys),'selection_policy':'79+ usable train weeks of 105; positive training-only MASE scale; train support round-robin state/commodity cap 250, mandatory 50 V1. Quality parity for 2022-24, not performance selection. All conflicting daily records excluded.'}
    for n,obj in [('approved_series.csv',mapping),('daily.csv',selected),('features.csv',frame),('split_manifest.csv',frame[MEMBERS]),('eligible_series.csv',actual),('weekly.csv',weekly)]: immutable(out/n,bytes_for(obj))
    immutable(out/'source_review.json',(json.dumps(stats,indent=2)+'\n').encode()); m={'status':'2022-24 selection only; 2025 not accessed or qualified','source_manifest_sha256':digest(root/'source_manifest.json'),'v1_selection_manifest_sha256':digest(base_dir/'manifest.json'),'preprocessing_sha256':{n:digest(root/'src'/n) for n in ('forecast_data.py','expanded_data.py')},'sha256':{p.name:digest(p) for p in sorted(out.iterdir()) if p.name!='manifest.json'},'coverage':coverage}
    immutable(out/'manifest.json',(json.dumps(m,indent=2)+'\n').encode());print(json.dumps(stats,indent=2),flush=True);return stats

def verify(root=ROOT):
    d=root/'data/prepared/expanded_v2'; m=json.loads((d/'manifest.json').read_text()); assert m['source_manifest_sha256']==digest(root/'source_manifest.json') and m['v1_selection_manifest_sha256']==digest(root/'data/prepared/qualified_selection/manifest.json')
    for n,h in m['preprocessing_sha256'].items(): assert digest(root/'src'/n)==h
    for n,h in m['sha256'].items(): assert digest(d/n)==h,n
    daily=load_rows(d/'daily.csv'); assert daily[DATE].dt.year.between(2022,2024).all(); mapping=pd.read_csv(d/'approved_series.csv',dtype={k:str for k in KEY}); assert mapping.unit.eq('INR/quintal').all() and mapping.series_id.is_unique
    f,e,w,_=build_features(daily,mapping); stored=pd.read_csv(d/'features.csv',parse_dates=['origin','target_week']); split=pd.read_csv(d/'split_manifest.csv',parse_dates=['origin','target_week']); assert f[MEMBERS].equals(stored[MEMBERS]) and f[MEMBERS].equals(split)
    cols=FEATURES+EXTRA+['seasonal','ses','target','mase_scale']; np.testing.assert_allclose(f[cols],stored[cols],rtol=1e-9,atol=1e-8,equal_nan=True); assert f[['State','Commodity','v1_cohort']].equals(stored[['State','Commodity','v1_cohort']]); return stored,mapping,w
if __name__=='__main__': run()
