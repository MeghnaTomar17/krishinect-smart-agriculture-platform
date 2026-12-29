"""Synthetic records only: detailed residual explanations, not holdout evaluation."""
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from inspect_2025_residuals import december_details

def row(market,day,prices):
    return ('S','D',market,'Wheat',1,'V','G',day,*prices)

def test_detail_keeps_duplicate_conflicting_and_missing_records_separate():
    dup=row('A','2025-12-28',(10.,30.,20.))
    conflict1=row('B','2025-12-28',(10.,30.,20.))
    conflict2=row('B','2025-12-28',(20.,30.,30.))
    averaged=row('B','2025-12-28',(15.,30.,25.))
    invalid=row('Z','2025-12-15',(10.,30.,5.))
    new=row('C','2025-12-31',(10.,30.,20.))
    d=december_details(Counter({dup:2,conflict1:1,conflict2:1,invalid:1}),Counter({dup:1,averaged:1,new:1}))
    assert d['daily']['2025-12-28']['original_exact_duplicate_excess']==1
    assert d['daily']['2025-12-28']['original_same_key_different_record']==2
    assert d['daily']['2025-12-28']['mirror_same_key_different_record']==1
    assert d['daily']['2025-12-31']['mirror_absent_key_day']==1
    assert d['original_absent_key_day_records'][0]['Modal_Price']==5.
    assert len(d['same_key_day_details'])==1
    assert [r['Modal_Price'] for r in d['same_key_day_details'][0]['original_records']]==[20.,30.]
    assert d['same_key_day_details'][0]['mirror_records'][0]['Modal_Price']==25.

def test_no_conflicting_records_in_common_only():
    common=row('A','2025-12-28',(10.,30.,20.))
    d=december_details(Counter({common:1}),Counter({common:1}))
    assert not d['same_key_day_details']
    assert not d['original_absent_key_day_records']
    assert d['summary']['exact_matches']==1
