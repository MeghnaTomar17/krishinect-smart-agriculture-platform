"""M05 full publisher verification, measurement audit, and frozen feature preflight.
Run locally without model fitting or holdout predictions.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from moisture_data import prepare, FEATURES

ROOT=Path(__file__).resolve().parents[1]
SPLIT=['origin','target_day','split']


def digest(path,algorithm='sha256'):
    with path.open('rb') as f: return hashlib.file_digest(f,algorithm).hexdigest()


def verify_sources(root):
    m=json.loads((root/'source_manifest.json').read_text(encoding='utf-8-sig')); raw=root/'data/raw'/m['source']
    assert len(m['files'])==15
    for name, spec in m['files'].items():
        p=raw/name
        assert p.is_file() and p.stat().st_size==spec['bytes'] and digest(p,'md5')==spec['md5'], name
        if spec.get('local_sha256'): assert digest(p)==spec['local_sha256'], name
        spec['local_sha256']=digest(p)
    return m,raw


def audit(raw):
    annual=[]
    for y in range(2016,2026):
        d=pd.read_csv(raw/f'{y}_V1.csv'); t=pd.to_datetime(d.timestamp,errors='raise')
        assert t.is_unique and t.is_monotonic_increasing and t.dt.year.eq(y).all() and (t.dt.minute%15==0).all() and (t.dt.second==0).all()
        days=(t.max().normalize()-t.min().normalize()).days+1
        a={'year':y,'rows':len(d),'start':str(t.min()),'end':str(t.max()),'missing_within_covered_days':int(days*96-len(d)),'missing_by_column':{k:int(v) for k,v in d.isna().sum().items()},'vwc_ranges':{c:[float(d[c].min()),float(d[c].max())] for c in ['SM_5cm','SM_50cm']},'invalid_core_values':{c:int((d[c].notna()&~d[c].between(0,100)).sum()) for c in ['SM_5cm','SM_50cm']},'rain_negative':int(d.Precipitation.lt(0).sum())}; annual.append(a)
    events=pd.read_csv(raw/'events_metadata.csv'); repair=pd.read_csv(raw/'repair_log.csv')
    assert pd.to_datetime(events.onset_time).dt.year.eq(events.year).all()
    return {'annual_audit':annual,'total_rows':sum(a['rows'] for a in annual),'rainfall_events':len(events),'repair_records':len(repair),'source_units':{'SM':'volumetric water content percent','rain':'mm per 15 min','timestamp':'IST UTC+05:30'},'scope':'single site, 50 cm next-day daily mean VWC; no irrigation interventions/thresholds'}


def verify_frozen(root, frame):
    prepared=root/'data/prepared'; manifest=json.loads((prepared/'manifest.json').read_text())
    assert manifest['source_manifest_sha256']==digest(root/'source_manifest.json')
    assert manifest['preprocessing_sha256']==digest(root/'src/moisture_data.py')
    for name,expected in manifest['sha256'].items(): assert digest(prepared/name)==expected, name
    frozen=pd.read_csv(prepared/'features.csv',parse_dates=['origin','target_day']); split=pd.read_csv(prepared/'split_manifest.csv',parse_dates=['origin','target_day'])
    assert frozen[SPLIT].equals(split) and frame[SPLIT].reset_index(drop=True).equals(split)
    assert list(frozen.columns)==SPLIT+FEATURES+['target']
    np.testing.assert_allclose(frame[FEATURES+['target']],frozen[FEATURES+['target']],rtol=1e-10,atol=1e-9)
    return frozen


def run(root=ROOT):
    m,raw=verify_sources(root); (root/'source_manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
    report=audit(raw); frame=prepare(raw).reset_index(drop=True); assert set(frame.split)=={'train','validation','test'} and frame.origin.is_unique
    assert (frame.target_day-frame.origin).dt.days.eq(1).all()
    prepared=root/'data/prepared'; prepared.mkdir(parents=True,exist_ok=True)
    for name,columns in [('features.csv',SPLIT+FEATURES+['target']),('split_manifest.csv',SPLIT)]:
        path=prepared/name; content=frame[columns].to_csv(index=False,lineterminator='\n',float_format='%.10f')
        if path.exists(): assert path.read_bytes()==content.encode(), 'Existing frozen split/feature mismatch'
        else: path.write_bytes(content.encode())
    manifest={'source_manifest_sha256':digest(root/'source_manifest.json'),'preprocessing_sha256':digest(root/'src/moisture_data.py'),'sha256':{n:digest(prepared/n) for n in ['features.csv','split_manifest.csv']},'split_counts':{k:int(v) for k,v in frame.split.value_counts().items()}}
    (prepared/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8'); verify_frozen(root,frame)
    report.update(files_verified=15,qualification='qualified offline and private Colab research with CC BY 4.0 attribution; no full training or heldout scoring',frozen=manifest,split_coverage={k:{'start':str(g.target_day.min().date()),'end':str(g.target_day.max().date())} for k,g in frame.groupby('split')}); (root/'reports').mkdir(exist_ok=True); (root/'reports/source_audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8'); print(json.dumps({k:report[k] for k in ['total_rows','rainfall_events','repair_records','frozen','split_coverage']},indent=2)); return frame

if __name__=='__main__': run()
