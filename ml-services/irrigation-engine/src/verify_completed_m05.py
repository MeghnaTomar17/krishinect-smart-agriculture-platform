"""Read-only verification of imported M05 run, apart from a temporary evidence view.
No model deserialization, training or held-out inference. Recompute scores from saved rows.
"""
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from final_persistence import (V1_FEATURES, V1_SPLIT, V1_NOTEBOOK, V1_SELECTION_SHA, VERSION,
    close, digest, read_json, require, verify_package, verify_v2, verify_completed, results_payload)
from moisture_data import FEATURES

ROOT=Path(__file__).resolve().parents[1]
KEY=['origin','target_day','split']
OWNER={'n':537,'mae':.3814847144614525,'rmse':.7336265561947687,'r2':.9520850543652752,'bias':-.005832945375791434}


def verify(root=ROOT):
    exp=root/'experiments'; repro=exp/'reproducibility'; v1=exp/'v1'; v2=exp/'v2-residual'; v3=exp/'v3-final-persistence'; prep=root/'data/prepared'
    require(digest(prep/'features.csv')==V1_FEATURES and digest(prep/'split_manifest.csv')==V1_SPLIT,'Frozen data changed')
    v1ident=read_json(v1/'identity.json'); v1sel=read_json(v1/'selection.json'); source=read_json(root/'source_manifest.json'); frozen=read_json(prep/'manifest.json')
    require(digest(v1/'selection.json')==V1_SELECTION_SHA and digest(v1/'split_manifest.csv')==V1_SPLIT and v1sel['split_sha256']==V1_SPLIT, 'V1 selection/split mismatch')
    require(v1ident['source_manifest']==digest(root/'source_manifest.json')==frozen['source_manifest_sha256'] and v1ident['preprocessing_code']==digest(root/'src/moisture_data.py')==frozen['preprocessing_sha256'] and v1ident['frozen_manifest']==digest(prep/'manifest.json') and v1ident['notebook_source']==digest(repro/'v1/notebooks/M05_Irrigation_EndToEnd.ipynb')==V1_NOTEBOOK and v1ident['feature_order']==FEATURES,'V1 identity mismatch')
    require(set(v1ident['data'])==set(source['files']) and len(source['files'])==15,'V1 source mismatch')
    for n,s in source['files'].items():
        p=root/'data/raw'/source['source']/n
        require(p.stat().st_size==s['bytes'] and digest(p)==s['local_sha256']==v1ident['data'][n],f'V1 source hash mismatch: {n}')
        with p.open('rb') as f: require(hashlib.file_digest(f,'md5').hexdigest()==s['md5'],f'Publisher checksum mismatch: {n}')
    expected=['ridge','random_forest','extra_trees','xgboost','catboost']; require(v1ident['candidate_names']==expected and set(v1sel['validation'])==set(expected)|{'persistence'},'V1 candidates mismatch')
    for family in expected:
        marker=read_json(v1/f'{family}.json'); require(marker['sha256']==digest(v1/f'{family}.joblib') and marker['validation']==v1sel['validation'][family],'V1 checkpoint mismatch')
    require(v1sel['winner']==min(v1sel['validation'],key=lambda n:(v1sel['validation'][n]['mae'],v1sel['validation'][n]['rmse'],n))=='persistence','V1 selection mismatch')
    # Assemble only an ephemeral view required by the original immutable v2 verifier.
    # The actual source archives and permanent imported runs are never rewritten.
    require(exp.resolve().is_relative_to(root.resolve()),'Unexpected temporary parent')
    with tempfile.TemporaryDirectory(prefix='audit-view-',dir=exp) as tmp:
        view=Path(tmp); require(view.resolve().is_relative_to(exp.resolve()),'Invalid temporary root')
        for target,src in [('notebooks/M05_Irrigation_EndToEnd.ipynb',repro/'v1/notebooks/M05_Irrigation_EndToEnd.ipynb'),('data/prepared/manifest.json',prep/'manifest.json')]:
            p=view/target;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
        shutil.copytree(v1,view/'experiments/v1');shutil.copytree(v2,view/'experiments/v2-residual');shutil.copytree(repro/'v2',view/'updates/v2')
        lineage=verify_v2(view)
    complete=verify_completed(v3); freeze=read_json(v3/'selection_freeze.json'); started=read_json(v3/'final_started.json'); meta=read_json(v3/'metadata.json'); export=read_json(v3/'export.json'); manifest=read_json(v3/'artifact_manifest.json')
    require(freeze['candidate']=='persistence' and freeze['version']==VERSION and freeze['candidate_type']=='deterministic_untrained_baseline' and freeze['holdout_count']==537 and freeze['package_sha256']==verify_package(repro/'v3') and freeze['frozen_manifest_sha256']==digest(prep/'manifest.json') and freeze['frozen_features_sha256']==V1_FEATURES and freeze['frozen_split_sha256']==V1_SPLIT,'V3 freeze mismatch')
    close(freeze['lineage'],lineage,'V3 selection lineage')
    require(started=={'candidate':'persistence','selection_sha256':digest(v3/'selection_freeze.json')},'V3 start marker mismatch')
    require(manifest['version']==VERSION and manifest['candidate']=='persistence' and set(manifest['sha256'])=={'export.json','reference_predictions.json','metadata.json','MODEL_CARD.md','selection_freeze.json'},'V3 export manifest mismatch')
    for n,h in manifest['sha256'].items(): require(digest(v3/n)==h,'V3 export checksum mismatch')
    require(meta['candidate']=='persistence' and meta['version']==VERSION and meta['trained_ml'] is False and meta['selection_sha256']==started['selection_sha256'] and export['candidate']=='persistence' and export['model_version']==VERSION and export['type']=='deterministic_untrained_baseline' and export['formula']=='prediction = origin_day_vwc_50cm_percent' and export['calibrated_interval'] is None and export['scope']==meta['scope'] and export['limitations']==meta['limitations'],'Export contract mismatch')
    # Compare stored values and identities against the frozen source; never call prediction for the 537 rows.
    frame=pd.read_csv(prep/'features.csv',parse_dates=KEY[:2]); split=pd.read_csv(prep/'split_manifest.csv',parse_dates=KEY[:2]); require(frame[KEY].equals(split),'Frozen membership differs')
    test=frame.loc[frame.split.eq('test')].reset_index(drop=True); rec=pd.read_csv(v3/'test_predictions.csv',parse_dates=KEY[:2]); require(len(rec)==len(test)==537 and rec[KEY].equals(test[KEY]) and rec.origin.is_unique,'Held-out membership mismatch')
    for col in ['target','SM_50cm']:np.testing.assert_allclose(rec[col],test[col],rtol=0,atol=1e-9)
    np.testing.assert_allclose(rec.prediction,rec.SM_50cm,rtol=0,atol=1e-12)
    residual=rec.prediction-rec.target; np.testing.assert_allclose(rec.residual_pred_minus_observed,residual,rtol=0,atol=1e-10);np.testing.assert_allclose(rec.absolute_error,abs(residual),rtol=0,atol=1e-10)
    require(rec.season.eq(np.where(rec.target_day.dt.month.isin([6,7,8,9]),'monsoon','non_monsoon')).all(),'Season mismatch')
    # Independent overall metric formula, from saved values only.
    observed=rec.target.to_numpy(dtype=float); predicted=rec.prediction.to_numpy(dtype=float)
    error=predicted-observed; centered=observed-np.mean(observed)
    metrics={'n':len(observed),'mae':float(np.linalg.norm(error,ord=1)/len(error)),
             'rmse':float(np.linalg.norm(error)/np.sqrt(len(error))), 'bias':float(np.sum(error)/len(error)),
             'r2':float(1-(np.linalg.norm(error)/np.linalg.norm(centered))**2)}
    original_metrics,seasons,years,analysis=results_payload(rec)
    close(metrics,original_metrics,'Independent metric formula parity')
    for expected_metrics in [OWNER,complete['metrics'],read_json(v3/'metrics.json'),meta['metrics']]:close(metrics,expected_metrics,'Held-out saved metrics')
    close(seasons,meta['seasonal'],'Seasonal');close(years,meta['yearly'],'Yearly');close(analysis,meta['residual'],'Residual');close(analysis,read_json(v3/'residual_analysis.json'),'Residual report')
    for name,key,expected in [('seasonal_metrics.csv','season',seasons),('yearly_metrics.csv','year',years)]:
        tab=pd.read_csv(v3/name,dtype={key:str}).set_index(key).to_dict('index');close(tab,expected,name)
    require(meta['holdout_start']==str(rec.target_day.min().date()) and meta['holdout_end']==str(rec.target_day.max().date()),'Holdout date mismatch')
    probes=read_json(v3/'reference_predictions.json');require(probes['candidate']=='persistence' and len(probes['probes'])==12,'Reference count mismatch')
    for p,row in zip(probes['probes'],rec.iloc[:12].itertuples()):
        close(p['origin_day_vwc_50cm_percent'],row.SM_50cm,'Reference input');close(p['estimated_next_day_vwc_50cm_percent'],row.prediction,'Reference output');require(p['origin']==str(row.origin.date()),'Reference date mismatch')
    return {'archive_runs_files':sum(p.is_file() for run in (v1,v2,v3) for p in run.iterdir()),'source_files':15,'v1_candidate_hashes':5,'v2_artifact_hashes':len(lineage['v2_artifacts']),'v3_completion_hashes':len(complete['sha256']),'v3_export_hashes':len(manifest['sha256']),'holdout_identities':len(rec),'metrics':metrics,'seasonal':seasons,'yearly':years,'residual':analysis,'holdout_start':meta['holdout_start'],'holdout_end':meta['holdout_end'],'v2_gates':lineage['gates'],'v2_challenger':lineage['cv_locked_challenger'],'references':12,'pinned':{n:digest(v3/n) for n in ('export.json','reference_predictions.json','metadata.json','artifact_manifest.json','MODEL_CARD.md','selection_freeze.json','final.json','final_started.json')}}


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
