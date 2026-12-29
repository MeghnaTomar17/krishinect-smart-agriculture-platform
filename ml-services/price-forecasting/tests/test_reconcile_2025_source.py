"""Pure synthetic source reconciliation checks; no real holdout access."""
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from reconcile_2025_source import compare,canonical

def record(day='2025-01-01', market='M', low=10., high=20., modal=15.):
    return ('S','D',market,'Wheat',1,'V','G',day,low,high,modal)

def test_exact_directional_duplicate_and_new_day():
    a=Counter({record():2,record(market='N',low=0.):1})
    b=Counter({record():1,record(market='N',low=None):1,record(day='2025-12-31'):3})
    r=compare(a,b)
    assert r['original_rows']==3 and r['mirror_rows']==5
    assert r['exact_matches']==1 and r['zero_bound_normalized_pairs']==1
    assert r['original_duplicate_excess']==1 and r['mirror_duplicate_excess']==2
    assert r['original_residual']==1 and r['mirror_residual']==3
    assert r['original_residual_reasons']=={'excess_duplicate_of_existing_exact_record':1}
    assert r['mirror_residual_reasons']=={'key_day_absent_from_other':3}
    assert r['residual_net_by_date']=={'2025-01-01':-1,'2025-12-31':3}

def test_no_reverse_normalization_and_no_modal_normalization():
    a=Counter({record(low=None):1,record(market='N',modal=0.):1})
    b=Counter({record(low=0.):1,record(market='N',modal=None):1})
    r=compare(a,b)
    assert r['zero_bound_normalized_pairs']==0
    assert r['original_residual']==r['mirror_residual']==2
    assert r['residual_net_by_date']=={}

def test_nan_is_not_null():
    assert canonical(float('nan'))!=canonical(None)

def test_unpaired_zero_not_mislabeled_as_exact_duplicate():
    a=Counter({record(low=None):1,record(low=0.):1})
    b=Counter({record(low=None):1})
    r=compare(a,b)
    assert r['zero_bound_normalized_pairs']==0
    assert r['original_residual_reasons']=={'same_key_day_different_record_or_multiplicity':1}
