"""Read-only V1 verification and immutable owner archive import (no pickle execution)."""
import json, zipfile, stat, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from forecast_data import FEATURES,HORIZONS,metrics
from qualified_preflight import digest, verify_training, MEMBERS, immutable
ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=Path.home()/'Downloads/M06_v1_completed_experiment.zip'

def run(root=ROOT, archive=ARCHIVE):
    source=root/'data/prepared/qualified_selection'; dest=root/'experiments/v1'
    candidate_names=['random_forest','lightgbm','xgboost']
    names={'identity.json','split_manifest.csv','eligible_series.csv','selection.json'}|{f'h{h}_{n}.{ext}' for h in HORIZONS for n in candidate_names for ext in ('json','joblib')}
    # Actual archive has 22 files (21 non-selection artifacts + selection).
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist(); files=[x for x in infos if not x.is_dir()]
        assert len(files)==len(names) and {x.filename for x in files}=={'v1/'+n for n in names}
        assert all(x.filename=='v1/' or x.filename in {'v1/'+n for n in names} for x in infos)
        assert all(not stat.S_ISLNK(x.external_attr>>16) for x in infos) and sum(x.file_size for x in files)<50_000_000 and z.testzip() is None
        payload={n:z.read('v1/'+n) for n in names}
    sha=lambda b:hashlib.sha256(b).hexdigest()
    identity=json.loads(payload['identity.json']); selection=json.loads(payload['selection.json'])
    refs={'manifest':root/'source_manifest.json','code':root/'src/forecast_data.py','mapping':source/'approved_series.csv','notebook_source':root/'notebooks/M06_Mandi_Price_Forecast_EndToEnd.ipynb','source_review':source/'source_review.json','qualified_selection_manifest':source/'manifest.json'}
    assert all(identity[k]==digest(p) for k,p in refs.items()), 'V1 identity differs from frozen package'
    assert identity['features']==FEATURES and identity['horizons']==list(HORIZONS) and identity['candidate_names']==candidate_names
    assert selection['split_sha256']==sha(payload['split_manifest.csv']) and selection['eligible_sha256']==sha(payload['eligible_series.csv'])
    frame,eligible=verify_training(root)
    import io
    split=pd.read_csv(io.BytesIO(payload['split_manifest.csv']),parse_dates=['origin','target_week']); assert split[MEMBERS].equals(frame[MEMBERS])
    saved_eligible=pd.read_csv(io.BytesIO(payload['eligible_series.csv'])); assert saved_eligible.series_id.equals(eligible.series_id)
    np.testing.assert_allclose(saved_eligible.drop(columns='series_id'),eligible.drop(columns='series_id'),rtol=1e-10,atol=1e-8)
    for h in HORIZONS:
        v=frame[(frame.horizon==h)&(frame.split=='validation')]; rec=selection['horizons'][str(h)]; res=rec['validation']; assert set(res)==set(candidate_names)|{'last_observed','seasonal_naive','exponential_smoothing'}
        for name,col in [('last_observed','last'),('seasonal_naive','seasonal'),('exponential_smoothing','ses')]:
            actual=metrics(v,v[col]); np.testing.assert_allclose(list(actual.values()),[res[name][k] for k in actual],rtol=1e-9,atol=1e-8)
        for name in candidate_names:
            stem=f'h{h}_{name}'; marker=json.loads(payload[stem+'.json']); assert marker['sha256']==sha(payload[stem+'.joblib']) and marker['validation']==res[name] and marker['validation']['n']==len(v)
        assert rec['winner']==min(res,key=lambda k:(res[k]['mase'],res[k]['mae'],k))
    for n,b in payload.items(): immutable(dest/n,b)
    report={'archive_sha256':digest(archive),'archive_bytes':archive.stat().st_size,'files':len(names),'crc':'pass','identity':'all six source hashes, feature/horizon/candidate identity match','baseline_metrics':'all nine recomputed','trained_metrics':'nine model hashes and candidate JSON agree with selection; raw predictions absent, no pickle deserialization or independent trained-score recomputation','selection':selection,'sha256':{n:sha(b) for n,b in sorted(payload.items())}}
    immutable(root/'reports/V1_ARCHIVE_VERIFICATION.json',(json.dumps(report,indent=2)+'\n').encode()); print('V1 verified',len(names),'files, 9 model hashes, 9 baseline metrics, 3 selection decisions')
    return report
if __name__=='__main__': run()
