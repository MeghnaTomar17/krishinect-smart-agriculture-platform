"""Selection-only unit fixtures, no real fitting or heldout scoring."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from residual_v2 import acceptance, block_upper, folds, predict, residual_target, seasonal, score
from moisture_data import FEATURES


def test_residual_reconstructs_persistence_and_change():
    df = pd.DataFrame({k: [10., 20.] for k in FEATURES}); df['target'] = [11., 18.]
    class Dummy:
        def predict(self, x):
            assert list(x.columns) == FEATURES
            return np.array([1., -2.])
    np.testing.assert_array_equal(residual_target(df), [1., -2.])
    np.testing.assert_array_equal(predict(Dummy(), df), df.target)


def test_chronological_folds_purge_and_reject_validation():
    dates = pd.date_range('2016-01-01', '2021-12-31')
    df = pd.DataFrame({'origin': dates, 'target_day': dates + pd.Timedelta(days=1), 'split': 'train'})
    df = df.loc[df.target_day.dt.year.le(2021)]
    for fit, valid in folds(df):
        assert fit.target_day.max() < valid.origin.min()
        assert valid.target_day.dt.year.nunique() == 1
    df.loc[df.index[-1], 'split'] = 'validation'
    with pytest.raises(ValueError): folds(df)


def test_acceptance_requires_every_gate():
    base = {'mae': 1., 'rmse': 2., 'bias': .1, 'n': 50}
    good = {'mae': .9, 'rmse': 1.9, 'bias': .1, 'n': 50}
    b = {'monsoon': base, 'non_monsoon': base}; g = {'monsoon': good, 'non_monsoon': good}
    assert all(acceptance(base, good, b, g, -.01).values())
    assert not acceptance(base, {**good, 'mae': .98}, b, g, -.01)['mae_improvement_at_least_5pct']
    assert not acceptance(base, {**good, 'rmse': 2.1}, b, g, -.01)['rmse_no_worse']
    assert not acceptance(base, {**good, 'bias': .2}, b, g, -.01)['bias_guard']
    assert not acceptance(base, good, b, {**g, 'monsoon': {**good, 'mae': 1.1}}, -.01)['season_guard']
    assert not acceptance(base, good, b, g, .01)['paired_block_upper_below_zero']


def test_block_comparison_and_season_bias():
    dates = pd.date_range('2022-05-01', periods=120)
    val = pd.DataFrame({'target_day': dates, 'SM_50cm': 10., 'target': 11.})
    pred = np.full(len(val), 11.)
    assert block_upper(val, pred) == -1.
    assert score(val.target, pred)['bias'] == 0.
    assert set(seasonal(val, pred)) == {'monsoon', 'non_monsoon'}
