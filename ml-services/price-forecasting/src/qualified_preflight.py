"""Source-qualified 2022-24 selection freeze; 2025 holdout is separately gated.
No model fitting or heldout evaluation. Original mirror and provisional rows remain intact.
"""
import hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from forecast_data import KEY, DATE, FEATURES, HORIZONS, prepare
ROOT=Path(__file__).resolve().parents[1]
MEMBERS=['series_id','origin','target_week','horizon','split']
COLUMNS=MEMBERS+FEATURES+['last','seasonal','ses','target','mase_scale']
COLUMNS=list(dict.fromkeys(COLUMNS))

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def bytes_for(frame): return frame.to_csv(index=False,lineterminator='\n',float_format='%.10f').encode()

def immutable(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): assert path.read_bytes()==data, f'Frozen file changed: {path.name}'
    else: path.write_bytes(data)

def json_bytes(obj): return (json.dumps(obj,indent=2)+'\n').encode()

def load_rows(path):
    return pd.read_csv(path,dtype={k:str for k in KEY},keep_default_na=False,na_values={'Min_Price':[''],'Max_Price':[''],'Modal_Price':['']},parse_dates=[DATE])

def assert_parity(report, years):
    indexed={a['year']:a for a in report['years']}
    for year in years:
        a=indexed[year]
        if a['status']!='compared' or a['remaining_after_directional_zero_bound_normalization']!=0 or a['eligible_upstream_rows']!=a['eligible_mirror_rows']:
            raise ValueError(f'Upstream record parity not qualified for {year}')
    return indexed

def freeze_training(root=ROOT):
    prep=root/'data/prepared'; out=prep/'qualified_selection'; raw=root/'data/raw/source-review-20261227'
    parity=json.loads((root/'reports/source_parity.json').read_text()); indexed=assert_parity(parity,(2022,2023,2024))
    assert parity['metadata_sha256']==digest(raw/'kaggle_metadata.json') and parity['mirror_cohort_sha256']==digest(prep/'maharashtra_wheat_audit.csv')
    meta=json.loads((raw/'kaggle_metadata.json').read_text()); assert meta['currentVersionNumber']==134 and 'INR per quintal' in meta['description'] and 'Government Open Data License - India' in meta['description']
    for year in (2022,2023,2024): assert digest(raw/f'kaggle_v134_{year}.download')==indexed[year]['upstream_sha256']
    provisional=pd.read_csv(prep/'provisional_series.csv',dtype=str); eligible=pd.read_csv(prep/'provisional_eligible.csv'); mapping=provisional.loc[provisional.series_id.isin(eligible.series_id)].copy(); assert len(mapping)==50
    mapping['unit']='INR/quintal'; daily=load_rows(prep/'maharashtra_wheat_audit.csv'); daily=daily.loc[daily[DATE].dt.year.le(2024)].merge(mapping[KEY],on=KEY,how='inner',validate='many_to_one').sort_values(KEY+[DATE]).reset_index(drop=True)
    assert len(daily)==sum(indexed[y]['eligible_mirror_rows'] for y in (2022,2023,2024))
    frame,actual,_=prepare(daily,mapping); assert set(frame.split)=={'train','validation'} and set(actual.series_id)==set(mapping.series_id)
    prior=pd.read_csv(prep/'provisional_split_manifest.csv',parse_dates=['origin','target_week']); expected=prior.loc[prior.split.ne('test'),MEMBERS].reset_index(drop=True); assert frame[MEMBERS].equals(expected)
    expected_holdout=prior.loc[prior.split.eq('test'),MEMBERS].reset_index(drop=True)
    # Training-file identity is independent of later 2025 parity report updates.
    review={'status':'qualified for training/validation 2022-24 ONLY; 2025 source parity separately required','approved_series':50,'unit':'INR/quintal','rights_evidence':'Original Kaggle v134 metadata description declares GODL-India; preserve attribution, no endorsement','unit_evidence':'Original Kaggle v134 explicitly declares INR per quintal for min/max/modal; 2022-24 selected series record parity; DMI primary dated row verification unavailable','aggregation_evidence':'Exact daily keys and prices retained; only observed directional zero-bound to null differences; no evidence of cross-series aggregation in compared cohort','source_manifest_sha256':digest(root/'source_manifest.json'),'source_metadata_sha256':parity['metadata_sha256'],'mirror_cohort_sha256':parity['mirror_cohort_sha256'],'parity_years':[indexed[y] for y in (2022,2023,2024)]}
    for name,obj in [('approved_series.csv',mapping),('qualified_daily_2022_24.csv',daily),('features.csv',frame[COLUMNS]),('split_manifest.csv',frame[MEMBERS]),('eligible_series.csv',actual)]: immutable(out/name,bytes_for(obj))
    immutable(out/'source_review.json',json_bytes(review))
    manifest={'status':'training and validation qualified; holdout NOT qualified','source_manifest_sha256':review['source_manifest_sha256'],'preprocessing_sha256':digest(root/'src/forecast_data.py'),'sha256':{name:digest(out/name) for name in ('approved_series.csv','qualified_daily_2022_24.csv','features.csv','split_manifest.csv','eligible_series.csv','source_review.json')},'counts':[{'horizon':int(h),'split':s,'rows':int(len(g))} for (h,s),g in frame.groupby(['horizon','split'])],'provisional_holdout_membership_sha256':hashlib.sha256(bytes_for(expected_holdout)).hexdigest(),'provisional_holdout_counts':{str(int(h)):int(len(g)) for h,g in expected_holdout.groupby('horizon')}}
    immutable(out/'manifest.json',json_bytes(manifest)); verify_training(root); return manifest

def verify_training(root=ROOT):
    out=root/'data/prepared/qualified_selection'; m=json.loads((out/'manifest.json').read_text()); assert m['source_manifest_sha256']==digest(root/'source_manifest.json') and m['preprocessing_sha256']==digest(root/'src/forecast_data.py')
    for name,h in m['sha256'].items(): assert digest(out/name)==h,name
    mapping=pd.read_csv(out/'approved_series.csv',dtype=str); assert len(mapping)==50 and mapping.unit.eq('INR/quintal').all()
    daily=load_rows(out/'qualified_daily_2022_24.csv'); assert daily[DATE].dt.year.between(2022,2024).all()
    frame,eligible,_=prepare(daily,mapping); frozen=pd.read_csv(out/'features.csv',parse_dates=['origin','target_week']); split=pd.read_csv(out/'split_manifest.csv',parse_dates=['origin','target_week'])
    assert set(frame.split)=={'train','validation'} and frame[MEMBERS].equals(split) and frozen[MEMBERS].equals(split)
    np.testing.assert_allclose(frame[COLUMNS[len(MEMBERS):]],frozen[COLUMNS[len(MEMBERS):]],rtol=1e-10,atol=1e-8)
    return frozen,eligible

def freeze_holdout(root=ROOT):
    prep=root/'data/prepared'; selection=prep/'qualified_selection'; dest=prep/'qualified_holdout'; training,_=verify_training(root)
    report=json.loads((root/'reports/source_parity.json').read_text()); indexed=assert_parity(report,(2022,2023,2024,2025)); raw=root/'data/raw/source-review-20261227'
    assert report['mirror_cohort_sha256']==digest(prep/'maharashtra_wheat_audit.csv') and digest(raw/'kaggle_v134_2025.download')==indexed[2025]['upstream_sha256']
    mapping=pd.read_csv(selection/'approved_series.csv',dtype=str); daily=load_rows(prep/'maharashtra_wheat_audit.csv'); hold=daily.loc[daily[DATE].dt.year.eq(2025)].merge(mapping[KEY],on=KEY,how='inner',validate='many_to_one').sort_values(KEY+[DATE]).reset_index(drop=True)
    assert len(hold)==indexed[2025]['eligible_mirror_rows']; combined=pd.concat([load_rows(selection/'qualified_daily_2022_24.csv'),hold],ignore_index=True); frame,_,_=prepare(combined,mapping)
    fit=frame.loc[frame.split.ne('test')].reset_index(drop=True); assert fit[MEMBERS].equals(training[MEMBERS]); np.testing.assert_allclose(fit[COLUMNS[len(MEMBERS):]],training[COLUMNS[len(MEMBERS):]],rtol=1e-10,atol=1e-8)
    test=frame.loc[frame.split.eq('test')].reset_index(drop=True); m=json.loads((selection/'manifest.json').read_text()); assert hashlib.sha256(bytes_for(test[MEMBERS])).hexdigest()==m['provisional_holdout_membership_sha256'], 'Holdout membership changed; source review required'
    for name,obj in [('qualified_daily_2025.csv',hold),('features.csv',test[COLUMNS]),('split_manifest.csv',test[MEMBERS])]: immutable(dest/name,bytes_for(obj))
    immutable(dest/'source_parity_2025.json',json_bytes(indexed[2025])); h={'training_manifest_sha256':digest(selection/'manifest.json'),'sha256':{n:digest(dest/n) for n in ('qualified_daily_2025.csv','features.csv','split_manifest.csv','source_parity_2025.json')}}; immutable(dest/'manifest.json',json_bytes(h)); return h

def verify_holdout(root=ROOT):
    prep=root/'data/prepared'; sel=prep/'qualified_selection'; dest=prep/'qualified_holdout'
    if not (dest/'manifest.json').is_file(): raise ValueError('2025 source parity and qualified holdout freeze missing; final evaluation prohibited')
    m=json.loads((dest/'manifest.json').read_text()); assert m['training_manifest_sha256']==digest(sel/'manifest.json')
    for name,h in m['sha256'].items(): assert digest(dest/name)==h,name
    e=json.loads((dest/'source_parity_2025.json').read_text()); assert_parity({'years':[e]},(2025,))
    frozen=pd.read_csv(dest/'features.csv',parse_dates=['origin','target_week']); split=pd.read_csv(dest/'split_manifest.csv',parse_dates=['origin','target_week']); train=json.loads((sel/'manifest.json').read_text())
    assert frozen[MEMBERS].equals(split) and hashlib.sha256(bytes_for(split)).hexdigest()==train['provisional_holdout_membership_sha256'] and frozen.split.eq('test').all()
    training,_=verify_training(root); mapping=pd.read_csv(sel/'approved_series.csv',dtype=str)
    rows=pd.concat([load_rows(sel/'qualified_daily_2022_24.csv'),load_rows(dest/'qualified_daily_2025.csv')],ignore_index=True)
    frame,_,_=prepare(rows,mapping); fit=frame.loc[frame.split.ne('test')].reset_index(drop=True); test=frame.loc[frame.split.eq('test')].reset_index(drop=True)
    assert fit[MEMBERS].equals(training[MEMBERS]) and test[MEMBERS].equals(split)
    np.testing.assert_allclose(fit[COLUMNS[len(MEMBERS):]],training[COLUMNS[len(MEMBERS):]],rtol=1e-10,atol=1e-8)
    np.testing.assert_allclose(test[COLUMNS[len(MEMBERS):]],frozen[COLUMNS[len(MEMBERS):]],rtol=1e-10,atol=1e-8)
    return frozen

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--holdout',action='store_true');a=p.parse_args();print(json.dumps(freeze_holdout() if a.holdout else freeze_training(),indent=2))
