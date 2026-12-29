"""Synthetic reproducibility regression tests; never use holdout or fit models."""
from pathlib import Path
import sys
import math
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from expanded_data import rolling_sample_std

@pytest.mark.parametrize("window,minimum",[(4,4),(12,10)])
def test_constant_valid_windows_exact_zero(window,minimum):
    values=pd.Series([1000.,3375.,2115.,2125.] + [2350.]*window)
    actual=rolling_sample_std(values,window,minimum)
    assert actual.iloc[-1] == 0.0
    assert not np.signbit(actual.iloc[-1])

@pytest.mark.parametrize("window,minimum",[(4,4),(12,10)])
def test_nonconstant_uses_sample_std(window,minimum):
    values=pd.Series([1000.,2300.,2500.,2400.] * 4)
    actual=rolling_sample_std(values,window,minimum)
    tail=values.iloc[-window:].tolist()
    mean=math.fsum(tail)/len(tail)
    expected=math.sqrt(math.fsum((v-mean)**2 for v in tail)/(len(tail)-1))
    np.testing.assert_allclose(actual.iloc[-1],expected,rtol=1e-9,atol=1e-8)
    pd.testing.assert_series_equal(actual,values.rolling(window,min_periods=minimum).std(ddof=1))

@pytest.mark.parametrize("window,minimum",[(4,4),(12,10)])
def test_insufficient_observations_remain_nan(window,minimum):
    values=pd.Series([2350.]*(minimum-1)+[np.nan]*(window-minimum+1))
    actual=rolling_sample_std(values,window,minimum)
    assert actual.isna().all()

def test_std12_minimum_observations_and_missing_positions():
    values=pd.Series([3800.]*10+[np.nan,np.nan])
    actual=rolling_sample_std(values,12,10)
    assert actual.iloc[:9].isna().all()
    assert (actual.iloc[9:]==0.0).all()
    values.iloc[0]=np.nan
    assert pd.isna(rolling_sample_std(values,12,10).iloc[-1])

def test_causal_trailing_windows():
    values=pd.Series([100.,120.,140.,160.,180.,200.,220.,240.,260.,280.,300.,320.,340.])
    changed=values.copy();changed.iloc[-1]=9999.
    for window,minimum in [(4,4),(12,10)]:
        pd.testing.assert_series_equal(rolling_sample_std(values,window,minimum).iloc[:-1],
                                       rolling_sample_std(changed,window,minimum).iloc[:-1])
