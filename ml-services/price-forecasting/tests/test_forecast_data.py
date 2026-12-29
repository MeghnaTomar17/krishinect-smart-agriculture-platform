"""Small deterministic fixtures for feature-time correctness, not training data."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from forecast_data import KEY, FEATURES, prepare, metrics

@pytest.fixture
def daily():
    dates = pd.date_range('2022-01-01','2025-12-28')
    keys = dict(zip(KEY,['State','District','Market','Wheat','1','Variety','Grade']))
    mode=100+np.arange(len(dates),dtype=float)
    rows=pd.DataFrame(keys|{'Arrival_Date':dates,'Min_Price':mode-1,'Modal_Price':mode,'Max_Price':mode+1})
    mapping=pd.DataFrame([keys|{'series_id':'fixture-a','unit':'fixture-unit'}])
    return rows,mapping

def test_target_horizon_and_past_features(daily):
    rows,mapping=daily; frame,eligible,_=prepare(rows,mapping)
    assert len(eligible)==1 and set(frame.split)=={'train','validation','test'}
    assert (frame.target_week-frame.origin).dt.days.eq(frame.horizon*7).all()
    probe=frame.loc[frame.split.eq('validation')].iloc[0]
    changed=rows.copy(); changed.loc[changed.Arrival_Date>probe.origin,'Modal_Price']+=1000
    changed.loc[changed.Arrival_Date>probe.origin,'Max_Price']+=1000
    modified,_,_=prepare(changed,mapping)
    match=modified.loc[modified.origin.eq(probe.origin)&modified.horizon.eq(probe.horizon)].iloc[0]
    np.testing.assert_allclose(probe[FEATURES].astype(float),match[FEATURES].astype(float))
    assert match.target!=probe.target

def test_duplicate_and_invalid_mapping(daily):
    rows,mapping=daily; duplicate=rows.iloc[[0]].copy(); duplicate['Modal_Price']+=.5
    _,_,audit=prepare(pd.concat([rows,duplicate]),mapping)
    assert audit['contradictory_rows']==2
    with pytest.raises(AssertionError): prepare(rows,pd.concat([mapping,mapping]))

def test_metrics_and_train_only_eligibility(daily):
    rows,mapping=daily; frame,eligible,_=prepare(rows,mapping)
    train=frame.loc[frame.split.eq('train')]; assert metrics(train,train.target)['mae']==0
    assert eligible.training_weeks.iloc[0]>60
    with pytest.raises(ValueError): prepare(rows.loc[rows.Arrival_Date.dt.year>=2024],mapping)


def test_unverified_units_never_authorize_model_preflight(daily):
    rows,mapping=daily; mapping=mapping.assign(unit='UNVERIFIED_SOURCE_NATIVE')
    with pytest.raises(ValueError,match='Unverified price unit'): prepare(rows,mapping)
    frame,eligible,_=prepare(rows,mapping,diagnostic_only=True)
    assert len(eligible)==1 and not frame.empty


def test_source_parity_requires_each_requested_year():
    from qualified_preflight import assert_parity
    good={'year':2024,'status':'compared','remaining_after_directional_zero_bound_normalization':0,'eligible_upstream_rows':10,'eligible_mirror_rows':10}
    blocked={'year':2025,'status':'upstream file unavailable'}
    assert 2024 in assert_parity({'years':[good,blocked]},(2024,))
    with pytest.raises(ValueError,match='2025'): assert_parity({'years':[good,blocked]},(2024,2025))
    with pytest.raises(ValueError,match='2024'): assert_parity({'years':[good|{'remaining_after_directional_zero_bound_normalization':1}]},(2024,))

def test_final_holdout_without_qualified_freeze_is_rejected(tmp_path):
    from qualified_preflight import verify_holdout
    with pytest.raises(ValueError,match='final evaluation prohibited'): verify_holdout(tmp_path)
