"""Tiny fixtures only; no real held-out records or training accessed."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from final_persistence import estimate, evaluate_records, results_payload, verify_owner_metrics, OWNER_V2, close, evaluate

@pytest.mark.parametrize('x',[0,12.5,100])
def test_identity(x):
    assert estimate(x)==x

@pytest.mark.parametrize('x',[-1,101,float('nan'),float('inf'),True,'20',None])
def test_invalid_input(x):
    with pytest.raises(ValueError): estimate(x)

def test_residual_and_season_metrics():
    origin=pd.to_datetime(['2024-01-01','2024-07-01','2025-01-01'])
    data=pd.DataFrame({'origin':origin,'target_day':origin+pd.Timedelta(days=1),'split':'test','SM_50cm':[10.,20.,30.],'target':[12.,18.,30.]})
    records=evaluate_records(data); metrics,seasons,years,residual=results_payload(records)
    np.testing.assert_array_equal(records.prediction,[10,20,30]); np.testing.assert_array_equal(records.residual_pred_minus_observed,[-2,2,0]); assert metrics['mae']==4/3 and metrics['bias']==0
    assert set(seasons)=={'monsoon','non_monsoon'} and set(years)=={'2024','2025'} and residual['exact_count']==1
    with pytest.raises(ValueError): evaluate_records(data.assign(split='validation'))

def test_owner_metric_gate():
    result={k:{'overall':v.copy()} for k,v in OWNER_V2.items()};verify_owner_metrics(result)
    result['huber']['overall']['mae']+=.01
    with pytest.raises(ValueError):verify_owner_metrics(result)

def test_metric_parity_mismatch():
    close({'mae':.1},{'mae':.1})
    with pytest.raises(ValueError):close({'mae':.2},{'mae':.1})

def test_local_evaluation_refused(tmp_path):
    with pytest.raises(ValueError,match='Colab only'): evaluate(tmp_path,tmp_path,{})
    assert not (tmp_path/'experiments').exists()
