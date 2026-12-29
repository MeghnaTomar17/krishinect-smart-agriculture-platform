"""Deterministic tiny fixtures; no generated training labels or training runs."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from moisture_data import prepare, FEATURES

def test_next_day_target_and_no_future_rain(tmp_path):
    timestamps=pd.date_range('2022-01-01','2022-01-15 23:45',freq='15min')
    day=timestamps.day.astype(float)
    rows=pd.DataFrame({'timestamp':timestamps,'SM_5cm':day,'SM_50cm':day+10,'Precipitation':1.})
    path=tmp_path/'2022_V1.csv'; rows.to_csv(path,index=False)
    frame=prepare(tmp_path,[2022]); probe=frame.iloc[0]
    assert probe.target==probe.SM_50cm+1 and probe.rain==96
    rows.loc[rows.timestamp.dt.normalize()>probe.origin,'Precipitation']=10.
    rows.to_csv(path,index=False); match=prepare(tmp_path,[2022]).loc[lambda d:d.origin==probe.origin].iloc[0]
    np.testing.assert_allclose(probe[FEATURES].astype(float),match[FEATURES].astype(float))

def test_calendar_gap_not_filled(tmp_path):
    timestamps=pd.date_range('2022-01-01','2022-01-20 23:45',freq='15min')
    rows=pd.DataFrame({'timestamp':timestamps,'SM_5cm':15.,'SM_50cm':25.,'Precipitation':0.})
    rows=rows.loc[rows.timestamp.dt.day.ne(12)]; rows.to_csv(tmp_path/'2022_V1.csv',index=False)
    frame=prepare(tmp_path,[2022]); assert not frame.target_day.dt.day.eq(12).any(); assert not frame.origin.dt.day.eq(12).any()


def test_frozen_manifest_rejects_mutation(tmp_path):
    import json, hashlib, pytest
    from preflight import verify_frozen, SPLIT
    root=tmp_path; (root/'src').mkdir(); (root/'data/prepared').mkdir(parents=True)
    (root/'source_manifest.json').write_text('{}'); (root/'src/moisture_data.py').write_text('# test fixture only')
    def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    dates=pd.to_datetime(['2022-01-02','2022-01-03']); frame=pd.DataFrame({'origin':dates,'target_day':dates+pd.Timedelta(days=1),'split':'validation',**{k:[1.,2.] for k in FEATURES},'target':[2.,3.]})
    prep=root/'data/prepared';frame.to_csv(prep/'features.csv',index=False); frame[SPLIT].to_csv(prep/'split_manifest.csv',index=False)
    manifest={'source_manifest_sha256':sha(root/'source_manifest.json'),'preprocessing_sha256':sha(root/'src/moisture_data.py'),'sha256':{k:sha(prep/k) for k in ['features.csv','split_manifest.csv']}}
    (prep/'manifest.json').write_text(json.dumps(manifest)); assert len(verify_frozen(root,frame))==2
    with (prep/'features.csv').open('a') as f: f.write('unexpected record')
    with pytest.raises(AssertionError): verify_frozen(root,frame)
