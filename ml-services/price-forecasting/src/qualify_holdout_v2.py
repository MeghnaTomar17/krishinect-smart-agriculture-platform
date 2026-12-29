"""Separate, owner-gated V2 2025 source qualification; no prediction or scoring."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
from expanded_data import ROOT,read_filtered,parity,build_features,verify
from qualified_preflight import MEMBERS,COLUMNS,digest,immutable,bytes_for,load_rows
from forecast_data import FEATURES
from expanded_data import EXTRA

def qualify(root,returned_run):
    if not __debug__: raise RuntimeError('Do not run with Python -O; qualification checks required')
    d=root/'data/prepared/expanded_v2'; out=root/'data/prepared/expanded_v2_holdout'; completion=returned_run/'COMPLETE.json'; assert completion.is_file() and (returned_run/'selection.json').is_file(),'Freeze and return completed V2 selection first'
    complete=json.loads(completion.read_text()); assert complete['status']=='selection only; 2025 holdout forbidden'
    for n,h in complete['sha256'].items():
        p=(returned_run/n).resolve(); assert p.is_relative_to(returned_run.resolve()) and p.is_file() and digest(p)==h
    identity=json.loads((returned_run/'identity.json').read_text()); assert identity['data_manifest']==digest(d/'manifest.json') and identity['protocol']==digest(root/'reports/V2_PROTOCOL.md'); assert set(json.loads((returned_run/'selection.json').read_text()))=={'1','2','4'}
    for n,h in identity['implementation'].items(): assert digest(root/'src'/n)==h
    training,mapping,_=verify(root); e=root/'data/raw/source-review-20261227'; up=e/'kaggle_v134_2025.download'; assert up.is_file(),'Original v134 2025 missing. Use existing SOURCE_QUALIFICATION_REVIEW.md acquisition instructions; do not evaluate holdout.'
    spec={s['name']:s['totalBytes'] for s in json.loads((e/'kaggle_files_page3.json').read_text())['datasetFiles']}; assert up.stat().st_size==spec['parquet/2025.parquet']; mp=root/'data/raw/hf-62ad5b4/mandi_daily_2025.parquet'; m=json.loads((root/'source_manifest.json').read_text()); assert digest(mp)==m['files'][mp.name]['sha256']
    # Pin exact owner-acquired and independently verified original, rather than size alone.
    assert digest(up)=='6a5f576d9ffad08bfee6f541bcde6c8d6f7f0df366b124a223bcf49abed37374','Unexpected original 2025 SHA-256'
    # Only frozen selected series; no cohort revision allowed after selection.
    source=read_filtered(up,2025,mapping); mirror=read_filtered(mp,2025,mapping); mismatch,report=parity(source,mirror); assert mismatch.empty and report['unexplained_records']==0,'2025 parity failed for frozen selected series; stop, do not remove series'
    combined=pd.concat([load_rows(d/'daily.csv'),mirror],ignore_index=True); f,_,_,_=build_features(combined,mapping,end='2025-12-28'); fit=f.loc[f.split.ne('test')].reset_index(drop=True); test=f.loc[f.split.eq('test')].reset_index(drop=True)
    assert len(test)>0 and test.origin.dt.year.eq(2025).all() and test.target_week.dt.year.eq(2025).all() and fit[MEMBERS].equals(training[MEMBERS]); cols=FEATURES+EXTRA+['seasonal','ses','target','mase_scale'];np.testing.assert_allclose(fit[cols],training[cols],rtol=1e-9,atol=1e-8,equal_nan=True)
    original=json.loads((root/'data/prepared/qualified_selection/manifest.json').read_text()); assert hashlib.sha256(bytes_for(test.loc[test.v1_cohort,MEMBERS])).hexdigest()==original['provisional_holdout_membership_sha256'],'Original V1 holdout membership differs; review'
    for n,data in [('features.csv',test),('split_manifest.csv',test[MEMBERS])]:immutable(out/n,bytes_for(data))
    report.update({'status':'source parity only, no forecasting evaluation','upstream_sha256':digest(up),'mirror_sha256':digest(mp),'training_manifest_sha256':digest(d/'manifest.json'),'selection_sha256':digest(returned_run/'selection.json'),'run_complete_sha256':digest(completion),'sha256':{n:digest(out/n) for n in ('features.csv','split_manifest.csv')},'counts':{str(h):len(g) for h,g in test.groupby('horizon')}}); immutable(out/'manifest.json',(json.dumps(report,indent=2)+'\n').encode());print('2025 source and holdout identity qualified only; no inference or evaluation. Separate final acceptance task required.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--returned-run',required=True,type=Path);a=p.parse_args();qualify(ROOT,a.returned_run.resolve())
