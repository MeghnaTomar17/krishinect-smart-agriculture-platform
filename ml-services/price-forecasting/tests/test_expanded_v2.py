"""V2 synthetic correctness checks only: no real-data model fitting or 2025 reads."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from expanded_data import KEY,DATE,EXTRA,STATES,COMMODITIES,parity,clean,build_features,choose_mapping
from forecast_data import FEATURES
from train_v2 import fold_frames,fit,predict,gates,interval_report,run_selection,prediction_rows,CANDIDATES,cv_run,candidate_run

@pytest.fixture(scope='module')
def sample():
    days=pd.date_range('2022-01-01','2024-12-29'); chunks=[]; maps=[]
    for i,(state,commodity) in enumerate([('Maharashtra','Wheat'),('Gujarat','Maize')]):
        keys=dict(zip(KEY,[state,'D','M',commodity,str(i+1),'Other','FAQ'])); price=1000+i*150+np.arange(len(days))*.5+10*np.sin(np.arange(len(days))/13)
        chunks.append(pd.DataFrame(keys|{DATE:days,'Min_Price':price-2,'Modal_Price':price,'Max_Price':price+2}));maps.append(keys|{'series_id':f'id{i}','unit':'INR/quintal','v1_cohort':i==0})
    mapping=pd.DataFrame(maps); daily=pd.concat(chunks,ignore_index=True); return daily,mapping

def test_parity_exact_directional_and_conflict(sample):
    src=sample[0].iloc[:3].copy(); mir=src.copy();src.iloc[0,src.columns.get_loc('Min_Price')]=0;mir.iloc[0,mir.columns.get_loc('Min_Price')]=np.nan
    bad,stats=parity(src,mir);assert bad.empty and stats['exact']==2 and stats['normalized_pairs']==1
    mir.iloc[1,mir.columns.get_loc('Modal_Price')]+=1;bad,stats=parity(src,mir);assert len(bad)==1 and stats['unexplained_records']==2
    bad,stats=parity(src,pd.concat([mir,mir.iloc[[2]]]));assert stats['unexplained_records']==3

def test_clean_quality(sample):
    d=sample[0].iloc[:4].copy(); dupe=d.iloc[[0]]; conflict=d.iloc[[1]].copy();conflict['Modal_Price']+=.1;bad=d.iloc[[2]].copy();bad[DATE]+=pd.Timedelta(days=10);bad['Modal_Price']=-1
    _,a=clean(pd.concat([d,dupe,conflict,bad])); assert a['exact_duplicates']==1 and a['conflicting_unique_rows']==2 and a['invalid_bounds_or_prices']==1

def test_all_features_causal(sample):
    daily,mapping=sample;f,_,_,_=build_features(daily,mapping); row=f.loc[f.split.eq('validation')].iloc[10];changed=daily.copy();mask=(changed[DATE]>row.origin)&changed.State.eq(row.State);changed.loc[mask,['Min_Price','Max_Price','Modal_Price']]+=1000
    g,_,_,_=build_features(changed,mapping);other=g.loc[(g.series_id==row.series_id)&(g.horizon==row.horizon)&(g.origin==row.origin)].iloc[0];np.testing.assert_allclose(row[FEATURES+EXTRA].astype(float),other[FEATURES+EXTRA].astype(float),equal_nan=True);assert other.target!=row.target

def test_exact_cadence_and_mase_fold(sample):
    d,m=sample;f,_,weekly,_=build_features(d,m);train=f.loc[f.split.eq('train')&f.horizon.eq(4)]
    folds=fold_frames(train,weekly);assert len(folds)==3
    for name,fit_frame,val in folds:
        assert fit_frame.target_week.max()<val.origin.min() and val.target_week.dt.year.eq(2023).all() and val.mase_scale.gt(0).all()
        assert not set(fit_frame.index)&set(val.index)
    # Change late training-week prices: the first fold scale cannot change.
    alt=weekly.copy();alt.loc[alt.week.ge(pd.Timestamp('2023-08-01')),'median']+=10000
    np.testing.assert_allclose(folds[0][2].mase_scale,fold_frames(train,alt)[0][2].mase_scale)

def test_pooled_residual_fit_tiny(sample):
    d,m=sample;f,_,_,_=build_features(d,m);train=f.loc[f.split.eq('train')&f.horizon.eq(1)].iloc[:20];test=f.loc[f.split.eq('validation')&f.horizon.eq(1)].iloc[:5].copy();test['series_id']='unseen-test-only'
    est=fit('ridge_residual',train); p=predict('ridge_residual',est,test); assert p.shape==(5,) and np.isfinite(p).all(); np.testing.assert_allclose(p,predict('ridge_residual',est,test))
    assert est.named_steps['preprocessing'].named_transformers_['ids'].categories_[0].tolist()==sorted(train.series_id.unique())

def test_gate_and_interval(sample):
    d,m=sample;f,_,_,_=build_features(d,m); val=f.loc[f.split.eq('validation')&f.horizon.eq(1)]; exact=prediction_rows(val,val.target.to_numpy(),'validation'); persist=prediction_rows(val,val['last'].to_numpy(),'validation');assert gates(exact,m)['passed'];assert not gates(persist,m)['passed']; i=interval_report(persist,exact);assert i['validation_coverage']==1 and i['mean_width']>0

def test_train_disabled_and_candidate_lock(sample,tmp_path):
    with pytest.raises(RuntimeError,match='Training disabled'):run_selection(tmp_path,'v2-expanded-test')
    with pytest.raises(AssertionError,match='Freeze CV'):candidate_run(tmp_path,1,'last_observed',None,None,None)

def test_candidate_cv_raw_predictions_and_resume(sample,tmp_path):
    d,m=sample;f,_,w,_=build_features(d,m);train=f.loc[f.split.eq('train')&f.horizon.eq(1)];folds=fold_frames(train,w);result=cv_run(tmp_path,1,'last_observed',folds); p=tmp_path/'h1/cv/last_observed/cv_predictions.csv';rows=pd.read_csv(p);assert len(rows)==sum(len(a) for _,_,a in folds);assert set(rows.fold)=={'tune1','tune2','calibration'};assert cv_run(tmp_path,1,'last_observed',folds)==result
    p.write_text('tampered');with_error=False
    with pytest.raises(AssertionError):cv_run(tmp_path,1,'last_observed',folds)

def test_scope_and_policy():
    assert len(STATES)==5 and len(COMMODITIES)==4 and len(CANDIDATES)==9
