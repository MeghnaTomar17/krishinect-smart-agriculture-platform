"""One-shot frozen V2 scoring, after independent 2025 source parity.

The separate qualification command must complete first. This module never tunes.
"""
import argparse
import importlib.metadata as md
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
from expanded_data import ROOT, KEY, EXTRA, augment, weekly_table, read_filtered, verify
from forecast_data import FEATURES, HORIZONS, metrics
from qualified_preflight import MEMBERS, digest, load_rows, immutable, bytes_for
from train_v2 import BASE, CANDIDATES, predict, gates, json_bytes

POLICY={
    'all':'Frozen validation winner only; no retrospective switch. MASE <= 1 (training-only one-week scale), MAE/RMSE no worse than seasonal naive and last observed, all estimates positive.',
    'challenger':'Repeat predeclared V2 validation improvement/bias/subgroup/bootstrap gates on holdout; baseline winner exempt from challenger-relative gate.',
    'snapshot':'Only forecast from next Sunday after final complete 2025 week, using observed inputs through prior Sunday. Private research snapshot; no 2026 observations, no live claim, no interval.',
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def additional_metrics(rows, values):
    y=rows.target.to_numpy(float)
    p=np.asarray(values,float)
    require(len(y)>0 and np.isfinite(y).all() and np.isfinite(p).all(), 'Invalid prediction array')
    abs_error=np.abs(p-y)
    denom=np.abs(y)+np.abs(p)
    return {**metrics(rows,p),'wape':float(abs_error.sum()/np.abs(y).sum()) if np.abs(y).sum()>0 else None,
            'smape':float(2*np.divide(abs_error,denom,out=np.zeros_like(abs_error),where=denom>0).mean())}

def assessment(rows, estimates, name, mapping):
    result=additional_metrics(rows,estimates)
    last=additional_metrics(rows,rows['last'])
    seasonal=additional_metrics(rows,rows.seasonal)
    flags={'positive':bool(np.all(np.asarray(estimates)>0)),'mase_at_most_one':result['mase']<=1,
           'mae_no_worse_than_benchmarks':result['mae']<=min(last['mae'],seasonal['mae']),
           'rmse_no_worse_than_benchmarks':result['rmse']<=min(last['rmse'],seasonal['rmse'])}
    challenge=None
    if name!='last_observed':
        challenge=gates(rows.assign(prediction=estimates),mapping)
        flags['challenger_gates']=challenge['passed']
    return {'qualified':all(flags.values()),'flags':flags,'selected':result,'last':last,'seasonal':seasonal,
            'mae_improvement_vs_last':1-result['mae']/last['mae'] if last['mae'] else None,'challenger':challenge}

def snapshot_features(weekly,mapping,origin,h):
    parts=[]
    for sid,g in weekly.groupby('series_id',sort=False):
        s=g.set_index('week')['median']; p=s.shift(1)
        base=pd.DataFrame({'last':p,'lag2':s.shift(2),'lag4':s.shift(4),'lag52':s.shift(52),
            'mean4':p.rolling(4,min_periods=4).mean(),'mean12':p.rolling(12,min_periods=10).mean(),
            'ses':p.ewm(alpha=.3,adjust=False,ignore_na=True).mean(),'seasonal':s.shift(52-h)})
        base['sin_week']=np.sin(2*np.pi*base.index.isocalendar().week.astype(float)/52.18)
        base['cos_week']=np.cos(2*np.pi*base.index.isocalendar().week.astype(float)/52.18)
        row=base.loc[[origin]].dropna(subset=FEATURES+['seasonal','ses']).copy()
        row['series_id']=sid;row['origin']=row.index
        parts.append(row.reset_index(drop=True))
    return augment(pd.concat(parts,ignore_index=True),weekly,mapping)

def evaluate(root,run,expected_complete,expected_holdout,permit=False):
    require(__debug__,'Do not run with Python -O')
    require(permit,'Explicit final evaluation authorization required')
    run=run.resolve()
    hold=root/'data/prepared/expanded_v2_holdout'
    require(digest(run/'COMPLETE.json')==expected_complete,'Selection checksum mismatch')
    require(digest(hold/'manifest.json')==expected_holdout,'Holdout checksum mismatch')
    completion=json.loads((run/'COMPLETE.json').read_text())
    manifest=json.loads((hold/'manifest.json').read_text())
    require(completion['status']=='selection only; 2025 holdout forbidden','Wrong selection status')
    require(manifest['status']=='source parity only, no forecasting evaluation' and manifest['unexplained_records']==0,'Source parity gate failed')
    require(manifest['run_complete_sha256']==expected_complete and manifest['selection_sha256']==digest(run/'selection.json'),'Selection linkage mismatch')
    require(manifest['training_manifest_sha256']==digest(root/'data/prepared/expanded_v2/manifest.json'),'Training linkage mismatch')
    for filename,sha in completion['sha256'].items():
        path=(run/filename).resolve()
        require(path.is_relative_to(run) and digest(path)==sha,'Selection payload mismatch')
    for filename,sha in manifest['sha256'].items():
        require(filename in ('features.csv','split_manifest.csv') and digest(hold/filename)==sha,'Holdout payload mismatch')
    identity=json.loads((run/'identity.json').read_text())
    require(identity['protocol']==digest(root/'reports/V2_PROTOCOL.md'),'Protocol mismatch')
    for filename,sha in identity['implementation'].items():
        require(digest(root/'src'/filename)==sha,'Implementation drift')
    require(platform.python_version()==identity['python'],'Python version mismatch')
    for dep,version in identity['dependencies'].items():
        require(md.version(dep)==version,f'Dependency drift: {dep}')
    _,mapping,_=verify(root)
    selection=json.loads((run/'selection.json').read_text())
    require(set(selection)=={'1','2','4'},'Selection horizons mismatch')
    rows=pd.read_csv(hold/'features.csv',parse_dates=['origin','target_week'])
    split=pd.read_csv(hold/'split_manifest.csv',parse_dates=['origin','target_week'])
    require(rows[MEMBERS].equals(split) and rows.split.eq('test').all() and rows.origin.dt.year.eq(2025).all() and rows.target_week.dt.year.eq(2025).all(),'Frozen holdout identity mismatch')
    require(not rows.duplicated(['series_id','origin','horizon']).any() and (rows.target_week-rows.origin).dt.days.eq(rows.horizon*7).all(),'Invalid chronology')
    require({str(h):len(g) for h,g in rows.groupby('horizon')}==manifest['counts'],'Holdout counts differ')
    raw=root/'data/raw'; up=raw/'source-review-20261227/kaggle_v134_2025.download'; mirror=raw/'hf-62ad5b4/mandi_daily_2025.parquet'
    require(digest(up)==manifest['upstream_sha256'] and digest(mirror)==manifest['mirror_sha256'],'Source changed since qualification')
    for h in HORIZONS:
        record=selection[str(h)]; name=record['winner']
        require(name in CANDIDATES and (name=='last_observed' or (record['cv_locked']==name and record['acceptance']['passed'])), 'Invalid frozen winner')
        if name not in BASE:
            require(f'h{h}/validation/{name}/model.joblib' in completion['sha256'],'Unmanifested selected binary')
    # One-shot marker BEFORE any prediction. Interrupted evaluation requires manual review.
    out=root/'experiments'/('final-'+run.name)
    out.mkdir(exist_ok=False)
    immutable(out/'STARTED.json',json_bytes({'policy':POLICY,'selection':expected_complete,'holdout':expected_holdout,'evaluation_code':digest(Path(__file__))}))
    import joblib
    # Deserialization is restricted to the owner-produced exact pinned selection run.
    reports={}; forecasts=[]
    models={}
    coverage={}
    for h in HORIZONS:
        s=selection[str(h)]
        name=s['winner']
        require(name in CANDIDATES and (name=='last_observed' or (s['cv_locked']==name and s['acceptance']['passed'])),'Invalid frozen winner')
        model_path=run/f'h{h}'/'validation'/name/'model.joblib'
        if name not in BASE:
            require(model_path.relative_to(run).as_posix() in completion['sha256'],'Unmanifested selected binary')
        model=joblib.load(model_path) if name not in BASE else None
        models[h]=(name,model)
        frame=rows.loc[rows.horizon.eq(h)].copy()
        estimate=predict(name,model,frame)
        reports[str(h)]=assessment(frame,estimate,name,mapping)
        reports[str(h)]['winner']=name
        frame['prediction']=estimate
        immutable(out/f'predictions-h{h}.csv',bytes_for(frame[MEMBERS+['target','prediction','last','seasonal','mase_scale']]))
        groups=[]
        for sid,g in frame.groupby('series_id'):
            groups.append({'series_id':sid,**additional_metrics(g,g.prediction)})
        immutable(out/f'per-series-h{h}.csv',bytes_for(pd.DataFrame(groups)))
        coverage[h]=set(frame.series_id)
    # Generate a forward historical snapshot, not replay predictions or use 2026 observations.
    daily=pd.concat([load_rows(root/'data/prepared/expanded_v2/daily.csv'),read_filtered(mirror,2025,mapping)],ignore_index=True)
    origin=pd.Timestamp('2026-01-04')
    # Exclude even partial week ending January 4; no future observations in features.
    daily=daily.loc[daily.Arrival_Date.le(pd.Timestamp('2025-12-28'))]
    weekly=weekly_table(daily,mapping,end=str(origin.date()))
    for h in HORIZONS:
        if not reports[str(h)]['qualified']: continue
        name,model=models[h]
        frame=snapshot_features(weekly,mapping,origin,h)
        frame=frame.loc[frame.series_id.isin(coverage[h]) & frame.v1_cohort]
        if frame.empty: continue
        for sid,value in zip(frame.series_id,predict(name,model,frame)):
            if not np.isfinite(value) or value<=0: continue
            forecasts.append({'series_id':sid,'horizon_days':h*7,'origin':str(origin.date()),'target_week':str((origin+pd.Timedelta(days=7*h)).date()),'last_observation_week':'2025-12-28','forecast_price':float(value),'candidate':name})
    immutable(out/'evaluation.json',json_bytes({'policy':POLICY,'results':reports,'snapshot_count':len(forecasts),'scope':'Private historical research; only V1 subset with complete features and holdout coverage emitted. No live forecast.'}))
    if forecasts:
        payload={'model_version':'2.0.0-research','status':'qualified_private_historical_snapshot','selection_sha256':manifest['selection_sha256'],'holdout_sha256':expected_holdout,'source_cutoff':'2025-12-28','forecasts':forecasts}
        immutable(out/'forecast-v2.json',json_bytes(payload))
    immutable(out/'COMPLETE.json',json_bytes({'status':'evaluation completed, inspect gates before promotion','sha256':{p.name:digest(p) for p in out.iterdir()}}))
    print(out, 'snapshot predictions:',len(forecasts))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--returned-run',type=Path,required=True);p.add_argument('--selection-sha256',required=True);p.add_argument('--holdout-sha256',required=True);p.add_argument('--allow-final-evaluation',action='store_true')
    a=p.parse_args();evaluate(ROOT,a.returned_run,a.selection_sha256,a.holdout_sha256,a.allow_final_evaluation)
