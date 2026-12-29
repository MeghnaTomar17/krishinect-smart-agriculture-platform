"""Synthetic final-qualification logic checks; never access real holdout."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evaluate_final_v2 import additional_metrics, snapshot_features, evaluate

def test_error_metrics_and_zero_handling():
    rows=pd.DataFrame({'target':[0.,100.,200.],'mase_scale':[10.,10.,20.]})
    m=additional_metrics(rows,[0.,110.,180.])
    assert m['mae']==10 and m['wape']==pytest.approx(.1)
    assert m['mase']==pytest.approx(2/3)
    assert m['smape']==pytest.approx((20/210+40/380)/3)
    assert m['bias']==pytest.approx(-10/3)

def test_evaluation_explicit_gate(tmp_path):
    with pytest.raises(ValueError,match='authorization'):
        evaluate(tmp_path,tmp_path,'x','y')
    assert not (tmp_path/'experiments').exists()

def test_snapshot_uses_only_prior_weeks():
    origin=pd.Timestamp('2026-01-04')
    weeks=pd.date_range('2022-01-02',origin,freq='W-SUN')
    weekly=pd.DataFrame({'series_id':'s','week':weeks,'median':100.+np.arange(len(weeks)),'count':5})
    mapping=pd.DataFrame({'series_id':['s'],'State':['Maharashtra'],'Commodity':['Wheat'],'v1_cohort':[True]})
    for h in (1,2,4):
        first=snapshot_features(weekly,mapping,origin,h)
        changed=weekly.copy();changed.loc[changed.week.eq(origin),'median']=999999
        second=snapshot_features(changed,mapping,origin,h)
        pd.testing.assert_frame_equal(first,second)
        assert first.iloc[0]['last']==weekly.iloc[-2]['median']
        assert first.iloc[0]['seasonal']==weekly.iloc[-1-(52-h)]['median']
