"""Additional validation-only metrics from a completed V2 selection run.

Never trains, reads 2025, or changes the frozen CV lock/selection.
"""
import argparse
import json
from pathlib import Path
import pandas as pd
from expanded_data import ROOT, verify
from evaluate_final_v2 import additional_metrics, require
from qualified_preflight import MEMBERS, digest, immutable, bytes_for
from train_v2 import CANDIDATES, HORIZONS

def report(root,run,expected_complete):
    require(__debug__,'Do not use Python -O')
    require(digest(run/'COMPLETE.json')==expected_complete,'Completion checksum mismatch')
    complete=json.loads((run/'COMPLETE.json').read_text())
    require(complete['status']=='selection only; 2025 holdout forbidden','Not selection-only run')
    for name,sha in complete['sha256'].items():
        path=(run/name).resolve()
        require(path.is_relative_to(run.resolve()) and digest(path)==sha,'Selection file hash mismatch')
    identity=json.loads((run/'identity.json').read_text())
    require(identity['data_manifest']==digest(root/'data/prepared/expanded_v2/manifest.json'),'Training manifest mismatch')
    frame,mapping,_=verify(root)
    mapping=mapping[['series_id','State','District','Market']]
    outcomes=[]; groups=[]
    for h in HORIZONS:
        expected=frame.loc[frame.horizon.eq(h)&frame.split.eq('validation'), MEMBERS].reset_index(drop=True)
        for name in CANDIDATES:
            relative=f'h{h}/validation/{name}/validation_predictions.csv'
            require(relative in complete['sha256'],'Missing candidate predictions')
            p=pd.read_csv(run/relative,parse_dates=['origin','target_week'])
            require(p[MEMBERS].equals(expected) and p.target_week.dt.year.eq(2024).all(),'Validation identity mismatch')
            f=frame.loc[frame.horizon.eq(h)&frame.split.eq('validation')].reset_index(drop=True)
            import numpy as np
            for col in ('target','mase_scale','last'):
                np.testing.assert_allclose(p[col],f[col],rtol=1e-9,atol=1e-8)
            outcomes.append({'horizon_days':h*7,'candidate':name,**additional_metrics(p,p.prediction)})
            g=p.merge(mapping,on=['series_id','State'],validate='many_to_one')
            for key,r in g.groupby(['State','District','Market']):
                groups.append({'horizon_days':h*7,'candidate':name,**dict(zip(('state','district','market'),key)),**additional_metrics(r,r.prediction)})
    dest=root/'experiments'/('validation-report-'+run.name)
    immutable(dest/'aggregate.csv',bytes_for(pd.DataFrame(outcomes)))
    immutable(dest/'per-market.csv',bytes_for(pd.DataFrame(groups)))
    immutable(dest/'COMPLETE.json',(json.dumps({'source_complete_sha256':expected_complete,'status':'validation only; no model selection changed','sha256':{n:digest(dest/n) for n in ('aggregate.csv','per-market.csv')}},indent=2)+'\n').encode())
    print(dest)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--returned-run',type=Path,required=True);p.add_argument('--selection-sha256',required=True);a=p.parse_args();report(ROOT,a.returned_run.resolve(),a.selection_sha256)
