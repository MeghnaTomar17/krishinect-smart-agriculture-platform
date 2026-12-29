"""Synthetic fixtures ONLY for helper regression; never production training labels."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from m04_data import *
from m04_train import *


def fixture():
    rows=[]
    for year in range(2000,2013):
        for crop in ['rice','wheat']:
            rows.append(dict(state='state',district='district',crop=crop,season='kharif',
                             year=year,area=10.,production=20.,yield_t_ha=float(year-1999)))
    return pd.DataFrame(rows)


def test_strict_history_and_holdout_invariance():
    split,info=freeze_splits(fixture(),2,2)
    a,h=build_features(split)
    altered=split.copy()
    altered.loc[altered.split!='train',TARGET]=99999.
    b,_=build_features(altered)
    pd.testing.assert_frame_equal(a[FEATURES],b[FEATURES])
    assert info['train_end'] == 2008
    row=a.loc[(a.crop=='rice') & (a.year==2003)].iloc[0]
    assert row.historical_median == 2 and row.historical_last==3
    assert a.loc[a.split=='test','historical_last'].eq(9).all()
    assert TARGET not in FEATURES and 'production' not in FEATURES
    assert len(h)==2


def test_prediction_guard_and_serialization(tmp_path):
    split,info=freeze_splits(fixture(),2,2)
    a,h=build_features(split)
    model=make_model('historical_median',{}).fit(a[FEATURES],a[TARGET])
    path=tmp_path/'model.joblib'
    dump_model(path,model)
    restored=verified_load(path,sha256(path))
    req={'state':'state','district':'district','crop':'rice','season':'kharif','year':2011}
    row=prediction_row(h,req,info['train_end'],info['test_end'])
    np.testing.assert_allclose(pred(model,row),pred(restored,row))
    for change in [{'crop':'unknown'},{'year':2026},{'year':2002},{'production':10}]:
        with pytest.raises(ValueError): prediction_row(h,req|change,info['train_end'],info['test_end'])
    with pytest.raises(ValueError): verified_load(path,'0'*64)


def test_ridge_pipeline_smoke():
    split,_=freeze_splits(fixture(),2,2)
    a,_=build_features(split)
    t=a[a.split=='train']
    model=make_model('ridge',{'alpha':10.,'solver':'lsqr'}).fit(t[FEATURES],t[TARGET])
    result=pred(model,a[a.split=='validation'][FEATURES])
    assert np.isfinite(result).all() and len(result)>0


def test_run_identity(tmp_path):
    run=bind_run(tmp_path/'run',{'config':1})
    assert bind_run(run,{'config':1})==run
    with pytest.raises(ValueError): bind_run(run,{'config':2})


def test_selection_freeze(tmp_path):
    a={'name':'ridge','validation':{'mae':2.,'rmse':2.},'bytes':10}
    b={'name':'historical_median','validation':{'mae':1.,'rmse':1.},'bytes':10}
    assert freeze_selection(tmp_path,[a,b])['winner']['name']=='historical_median'
    with pytest.raises(ValueError): freeze_selection(tmp_path,[a])


def test_candidate_selection_rejects_test_rows(tmp_path):
    split,_=freeze_splits(fixture(),2,2)
    a,_=build_features(split)
    with pytest.raises(ValueError,match="only train and validation"):
        train_candidates(tmp_path,a,{})
