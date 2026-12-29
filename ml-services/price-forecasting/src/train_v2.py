"""Frozen V2 selection: CPU only; full fit only upon explicit Colab opt-in."""
import hashlib,json,math,os,platform,tempfile,importlib.metadata as md
from pathlib import Path
import numpy as np
import pandas as pd
from forecast_data import FEATURES,HORIZONS,metrics
from expanded_data import EXTRA,CAT,verify
from qualified_preflight import MEMBERS,digest,immutable,bytes_for
SEED=42
BASE={'last_observed':'last','seasonal_naive':'seasonal','exponential_smoothing':'ses'}
CANDIDATES={
 'last_observed':{'baseline':'last'},'seasonal_naive':{'baseline':'seasonal'},'exponential_smoothing':{'baseline':'ses'},
 'rf_original8':{'family':'rf','features':'original','residual':False,'params':{'n_estimators':100,'max_depth':12,'min_samples_leaf':5}},
 'rf_pooled':{'family':'rf','features':'pooled','residual':False,'params':{'n_estimators':120,'max_depth':12,'min_samples_leaf':8}},
 'lightgbm_direct':{'family':'lightgbm','features':'pooled','residual':False,'params':{'n_estimators':150,'max_depth':6,'num_leaves':31,'min_child_samples':20,'learning_rate':.05,'reg_lambda':1.}},
 'xgboost_direct':{'family':'xgboost','features':'pooled','residual':False,'params':{'n_estimators':150,'max_depth':4,'learning_rate':.05,'min_child_weight':5,'reg_lambda':2.,'subsample':.9,'colsample_bytree':.9}},
 'ridge_residual':{'family':'ridge','features':'pooled','residual':True,'params':{'alpha':20.}},
 'lightgbm_residual':{'family':'lightgbm','features':'pooled','residual':True,'params':{'n_estimators':120,'max_depth':4,'num_leaves':15,'min_child_samples':30,'learning_rate':.05,'reg_lambda':2.}}
}
# Assessment origins within 2023 only; train targets must strictly precede first assessment origin.
FOLDS=(('tune1','2023-05-07','2023-07-02'),('tune2','2023-07-09','2023-09-03'),('calibration','2023-09-10','2023-12-31'))
POLICY={'seed':SEED,'folds':FOLDS,'cv_lock':'lowest pooled tuning-fold MAE, then RMSE, MASE, candidate name; calibration fold excluded','validation_gates':{'mae_gain_min':.05,'rmse_no_increase':True,'mase_no_increase':True,'bias_allowance':'abs bias <= baseline abs bias + 0.05 baseline MAE','state_commodity_v1_degradation_max':.10,'market_degradation_max':.20,'subgroup_min_n':30,'bootstrap_upper_delta_mae_lt':0,'bootstrap_blocks_weeks':4,'bootstrap_repeats':1000},'calibration':'90% pooled absolute error empirical finite-sample quantile, separate last chronological training fold; validation coverage/width descriptive only, no qualified intervals','fallback':'last observed whenever locked challenger is baseline itself or fails any validation gate; no post hoc switch','horizon_weeks':list(HORIZONS),'candidates':CANDIDATES}

def json_bytes(x):return (json.dumps(x,indent=2,allow_nan=False,default=str)+'\n').encode()

def model_for(name):
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import OneHotEncoder,StandardScaler
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    cfg=CANDIDATES[name]; params=cfg['params']; family=cfg['family']; pooled=cfg['features']=='pooled'
    numeric=FEATURES+EXTRA if pooled else FEATURES
    transformer=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True)),('scale',StandardScaler())]),numeric)]+([('ids',OneHotEncoder(handle_unknown='ignore'),CAT)] if pooled else []),sparse_threshold=1.0)
    if family=='rf': model=RandomForestRegressor(**params,random_state=SEED,n_jobs=2)
    elif family=='ridge': model=Ridge(**params,solver='lsqr')
    elif family=='lightgbm':
        from lightgbm import LGBMRegressor
        model=LGBMRegressor(**params,random_state=SEED,n_jobs=2,verbosity=-1,deterministic=True,force_col_wise=True)
    elif family=='xgboost':
        from xgboost import XGBRegressor
        model=XGBRegressor(**params,random_state=SEED,n_jobs=2,tree_method='hist',device='cpu')
    else: raise ValueError(family)
    return Pipeline([('preprocessing',transformer),('regressor',model)])

def fit(name,train):
    if name in BASE:return None
    estimate=model_for(name); y=train.target.to_numpy()-(train['last'].to_numpy() if CANDIDATES[name]['residual'] else 0);estimate.fit(train,y);return estimate

def predict(name,model,assess):
    if name in BASE:return assess[BASE[name]].to_numpy()
    p=np.asarray(model.predict(assess),dtype=float)
    if CANDIDATES[name]['residual']:p+=assess['last'].to_numpy()
    assert np.isfinite(p).all();return p # no validation-informed clipping

def fold_frames(train,weekly):
    assert train.split.eq('train').all() and train.target_week.dt.year.le(2023).all()
    output=[]
    for fold,start,end in FOLDS:
        start,end=pd.Timestamp(start),pd.Timestamp(end); fit_rows=train.loc[train.target_week.lt(start)]; val=train.loc[train.origin.between(start,end)&train.target_week.le(end)].copy()
        # MASE denominator for each fold computed only from observed weekly prices strictly before assessment origin.
        hist=weekly.loc[weekly.week.lt(start)].sort_values(['series_id','week']); scales=hist.groupby('series_id')['median'].apply(lambda s:s.diff().abs().mean()); scales=scales.loc[np.isfinite(scales)&scales.gt(0)]
        val['mase_scale']=val.series_id.map(scales); val=val.loc[val.mase_scale.notna()]
        assert len(fit_rows)>0 and len(val)>0 and fit_rows.target_week.max()<val.origin.min() and not set(fit_rows.index)&set(val.index)
        output.append((fold,fit_rows,val))
    return output

def prediction_rows(data,p,fold):
    return data[MEMBERS+['target','mase_scale','State','Commodity','v1_cohort']].assign(prediction=p,last=data['last'],fold=fold)

def score_rows(rows):return metrics(rows,rows.prediction)

def group_metrics(rows,mapping):
    f=rows.merge(mapping[['series_id','District','Market']],on='series_id',validate='many_to_one'); result=[]
    for grouping in [('State',),('Commodity',),('State','District','Market'),('series_id',),('v1_cohort',)]:
        for key,g in f.groupby(list(grouping),dropna=False):
            result.append({'grouping':'/'.join(grouping),'group':str(key),**score_rows(g),'baseline_mae':metrics(g,g['last'])['mae']})
    return pd.DataFrame(result)

def bootstrap_delta(rows,repeats=1000):
    # All markets in the same non-overlapping 4-week calendar block resampled jointly.
    r=rows.copy(); r['block']=((r.origin-r.origin.min()).dt.days//28); r['delta']=abs(r.prediction-r.target)-abs(r['last']-r.target);agg=r.groupby('block').delta.agg(['sum','count']); assert len(agg)>=4
    rng=np.random.default_rng(SEED); idx=rng.integers(0,len(agg),size=(repeats,len(agg))); delta=agg['sum'].to_numpy()[idx].sum(1)/agg['count'].to_numpy()[idx].sum(1)
    return {'lower':float(np.quantile(delta,.025)),'upper':float(np.quantile(delta,.975)),'blocks':len(agg),'repeats':repeats}

def gates(rows,mapping):
    a=score_rows(rows); b=metrics(rows,rows['last']); gm=group_metrics(rows,mapping); group=gm.loc[gm.n.ge(30)&gm.grouping.isin(['State','Commodity','State/District/Market','v1_cohort'])].copy(); group['limit']=np.where(group.grouping.eq('State/District/Market'),.20,.10); group['passed']=group.mae.le(group.baseline_mae*(1+group.limit)+1e-10); ci=bootstrap_delta(rows)
    flags={'mae':a['mae']<=.95*b['mae'] and b['mae']>0,'rmse':a['rmse']<=b['rmse'],'mase':a['mase']<=b['mase'],'bias':abs(a['bias'])<=abs(b['bias'])+.05*b['mae'],'subgroups':bool(group.passed.all()),'block_bootstrap':ci['upper']<0}
    return {'passed':all(flags.values()),'flags':flags,'challenger':a,'baseline':b,'delta_mae_ci':ci,'subgroup_count':len(group),'failed_subgroups':group.loc[~group.passed].to_dict('records')}

def interval_report(cal,val):
    abs_err=np.sort(np.abs(cal.prediction-cal.target).to_numpy()); n=len(abs_err); rank=math.ceil((n+1)*.9)
    if rank>n or n<30:return {'status':'insufficient calibration; no interval','n':n}
    q=float(abs_err[rank-1]); hit=(np.abs(val.prediction-val.target)<=q); return {'status':'exploratory only; omitted from qualified inference contract','calibration_n':n,'level':.9,'radius_inr_quintal':q,'validation_n':len(val),'validation_coverage':float(hit.mean()),'mean_width':2*q,'calibration_caveat':'chronological split residuals, final model refit and temporal dependence invalidate exchangeable guarantee'}

def read_predictions(path):return pd.read_csv(path,parse_dates=['origin','target_week'])

def verify_candidate(p):
    record=json.loads((p/'complete.json').read_text()); assert all(digest(p/n)==h for n,h in record['sha256'].items()); return record

def cv_run(run,h,name,folds):
    path=run/f'h{h}'/'cv'/name; path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): return verify_candidate(path)
    tmp=Path(tempfile.mkdtemp(prefix=f'.{name}-pending-',dir=path.parent)); cv=[]; fold_records=[]
    for fold,fit_rows,assess in folds:
        estimator=fit(name,fit_rows); pred=predict(name,estimator,assess); rows=prediction_rows(assess,pred,fold); cv.append(rows); fold_records.append({'fold':fold,'fit_n':len(fit_rows),'fit_latest_target':str(fit_rows.target_week.max().date()),'assessment_first_origin':str(assess.origin.min().date()),**score_rows(rows)})
    cv=pd.concat(cv,ignore_index=True); cv.to_csv(tmp/'cv_predictions.csv',index=False)
    record={'candidate':name,'config':CANDIDATES[name],'horizon':h,'folds':fold_records,'cv_tuning':score_rows(cv.loc[cv.fold.ne('calibration')]),'calibration':score_rows(cv.loc[cv.fold.eq('calibration')]),'sha256':{'cv_predictions.csv':digest(tmp/'cv_predictions.csv')}}
    (tmp/'complete.json').write_bytes(json_bytes(record)); tmp.rename(path);return verify_candidate(path)

def candidate_run(run,h,name,train,val,mapping):
    import joblib
    assert (run/f'h{h}'/'cv_lock.json').is_file(), 'Freeze CV selection before validation'
    path=run/f'h{h}'/'validation'/name; path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): return verify_candidate(path)
    # An interrupted temporary candidate is never accepted or overwritten. A new temp directory can retry that candidate.
    tmp=Path(tempfile.mkdtemp(prefix=f'.{name}-pending-',dir=path.parent)); estimator=fit(name,train); prediction=predict(name,estimator,val); vr=prediction_rows(val,prediction,'validation'); vr.to_csv(tmp/'validation_predictions.csv',index=False);group_metrics(vr,mapping).to_csv(tmp/'validation_subgroups.csv',index=False)
    if estimator is not None:
        joblib.dump(estimator,tmp/'model.joblib',compress=3); np.testing.assert_allclose(predict(name,joblib.load(tmp/'model.joblib'),val.iloc[:12]),prediction[:12],rtol=1e-9,atol=1e-7)
    record={'candidate':name,'config':CANDIDATES[name],'horizon':h,'validation':score_rows(vr),'sha256':{f.name:digest(f) for f in sorted(tmp.iterdir())}}
    (tmp/'complete.json').write_bytes(json_bytes(record)); tmp.rename(path);return verify_candidate(path)

def preflight(root):
    frame,mapping,weekly=verify(root); print('qualified selection rows',len(frame),'series',len(mapping)); detail=[]
    for h in HORIZONS:
        train=frame.loc[frame.horizon.eq(h)&frame.split.eq('train')]; val=frame.loc[frame.horizon.eq(h)&frame.split.eq('validation')]; assert len(val)>0
        folds=fold_frames(train,weekly); detail.append({'horizon':h,'train':len(train),'validation':len(val),'folds':[{'name':n,'train':len(t),'assessment':len(a),'series':a.series_id.nunique()} for n,t,a in folds]})
    print(json.dumps(detail,indent=2));return frame,mapping,weekly,detail

def run_selection(root,run_id,*,permit=False):
    if not permit:raise RuntimeError('Training disabled; explicitly enable only in Colab')
    assert run_id.startswith('v2-expanded-') and run_id.replace('-','').isalnum(); frame,mapping,weekly,detail=preflight(root)
    run=root/'experiments'/run_id; run.mkdir(parents=True,exist_ok=True)
    identity={'data_manifest':digest(root/'data/prepared/expanded_v2/manifest.json'),'protocol':digest(root/'reports/V2_PROTOCOL.md'),'implementation':{n:digest(root/'src'/n) for n in ('expanded_data.py','train_v2.py','forecast_data.py')},'python':platform.python_version(),'dependencies':{p:md.version(p) for p in ['numpy','pandas','scikit-learn','joblib','lightgbm','xgboost','pyarrow']},'policy':POLICY,'fold_inventory':detail}; immutable(run/'identity.json',json_bytes(identity)); immutable(run/'policy.json',json_bytes(POLICY));immutable(run/'split_manifest.csv',bytes_for(frame[MEMBERS]));
    selection={}; all_metrics=[]
    for h in HORIZONS:
        train=frame.loc[frame.horizon.eq(h)&frame.split.eq('train')];val=frame.loc[frame.horizon.eq(h)&frame.split.eq('validation')]; folds=fold_frames(train,weekly)
        cv_records={name:cv_run(run,h,name,folds) for name in CANDIDATES}
        # CV lock only; calibration and validation metrics not used to choose challenger.
        locked=min(cv_records,key=lambda n:(cv_records[n]['cv_tuning']['mae'],cv_records[n]['cv_tuning']['rmse'],cv_records[n]['cv_tuning']['mase'],n))
        immutable(run/f'h{h}'/'cv_lock.json',json_bytes({'locked':locked,'cv_records':cv_records}))
        records={name:candidate_run(run,h,name,train,val,mapping) for name in CANDIDATES}
        vp=run/f'h{h}'/'validation'
        challenger=read_predictions(vp/locked/'validation_predictions.csv'); gate=gates(challenger,mapping); winner=locked if locked!='last_observed' and gate['passed'] else 'last_observed'
        wp=vp/winner; cv=read_predictions(run/f'h{h}'/'cv'/winner/'cv_predictions.csv'); vr=read_predictions(wp/'validation_predictions.csv'); result={'cv_locked':locked,'winner':winner,'acceptance':gate,'interval_assessment':interval_report(cv.loc[cv.fold.eq('calibration')],vr),'all_candidates':records,'selected_validation':score_rows(vr),'v1_subset_validation':score_rows(vr.loc[vr.v1_cohort]),'expanded_only_validation':score_rows(vr.loc[~vr.v1_cohort]) if (~vr.v1_cohort).any() else None};selection[str(h)]=result
        for name,rec in records.items():
            rows=read_predictions(vp/name/'validation_predictions.csv'); all_metrics.append({'horizon':h,'candidate':name,**rec['validation'],'v1_subset_mae':score_rows(rows.loc[rows.v1_cohort])['mae'],'expanded_only_mae':score_rows(rows.loc[~rows.v1_cohort])['mae'] if (~rows.v1_cohort).any() else None})
        print('horizon',h,'CV lock',locked,'selected',winner,flush=True)
    immutable(run/'validation_metrics.csv',bytes_for(pd.DataFrame(all_metrics)));immutable(run/'selection.json',json_bytes(selection)); files=[p for p in run.rglob('*') if p.is_file() and p.name!='COMPLETE.json' and not any(part.startswith('.') for part in p.relative_to(run).parts)]; immutable(run/'COMPLETE.json',json_bytes({'status':'selection only; 2025 holdout forbidden','sha256':{p.relative_to(run).as_posix():digest(p) for p in sorted(files)}})); return selection
