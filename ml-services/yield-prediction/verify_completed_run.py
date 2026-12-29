"""Read-only M04 integrity, frozen membership and recorded metric check; optional parity."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from m04_data import KEY, TARGET
from m04_train import CANDIDATES, metrics


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(parity=False):
    run = ROOT / 'experiments/des_1997_2023_v1'
    data = ROOT / 'data/prepared'
    identity, final, selection = (read(run / n) for n in ('run_identity.json','final_completed.json','selection.json'))
    for name, digest in final['sha256'].items():
        require(sha(run/name) == digest, 'Final file mismatch: '+name)
    require(sha(run/'selection.json') == final['selection_sha256'], 'Selection digest mismatch')
    comparison = read(run/'validation_comparison.json')
    require(selection['all_candidates'] == comparison, 'Comparison mismatch')
    for c in comparison:
        base=run/'candidates'/c['name']
        require(read(base/'completed.json') == c and sha(base/'model.joblib') == c['sha256'], 'Candidate mismatch')
    winner = min(comparison, key=lambda c:(c['validation']['mae'],c['validation']['rmse'],c['bytes'],CANDIDATES.index(c['name'])))
    require(winner == selection['winner'] and winner['name']=='random_forest','Selection not validation winner')
    for name, digest in read(data/'manifest.json')['sha256'].items():
        require(sha(data/name) == digest, 'Prepared data mismatch: '+name)
    for field, name in [('cleaned_sha256','cleaned.csv'),('split_manifest_sha256','split_manifest.csv'),('feature_manifest_sha256','feature_manifest.csv')]:
        require(sha(data/name)==identity[field], 'Run identity mismatch: '+name)
    for name,digest in identity['code_sha256'].items():
        require(sha(ROOT/'src'/name)==digest, 'Training code mismatch: '+name)
    require(sha(ROOT/'data/raw/des-source.zip')==identity['archive_sha256'],'Source ZIP mismatch')
    require(sha(ROOT/'data/raw/crop-wise-area-production-yield.csv')==identity['csv_sha256'],'Source CSV mismatch')
    split=pd.read_csv(data/'split_manifest.csv'); membership=pd.read_csv(data/'feature_manifest.csv')
    clean=pd.read_csv(data/'cleaned.csv'); pred=pd.read_csv(run/'test_predictions.csv')
    require(split.row_id.is_unique and membership.row_id.is_unique and pred.row_id.is_unique,'Duplicate row IDs')
    require(len(clean)==len(split),'Clean/split size mismatch')
    require(split[KEY+['year']].reset_index(drop=True).equals(clean[KEY+['year']].reset_index(drop=True)), 'Clean/split key mismatch')
    expected=np.where(split.year.le(2016),'train',np.where(split.year.le(2019),'validation','test'))
    require(np.array_equal(expected, split.split),'Chronological split mismatch')
    joined=membership.merge(split[['row_id','split']],on='row_id',how='left',validate='one_to_one',suffixes=('','_frozen'))
    require(joined.split.eq(joined.split_frozen).all(),'Supported split mismatch')
    require(set(pred.row_id)==set(membership.loc[membership.split.eq('test'),'row_id']),'Holdout membership mismatch')
    actual=pred.merge(clean[KEY+['year',TARGET]],on=KEY+['year'],validate='one_to_one',suffixes=('','_source'))
    require(len(actual)==len(pred) and np.allclose(actual[TARGET],actual[TARGET+'_source'],rtol=1e-10,atol=1e-10),'Observed yield mismatch')
    require(np.allclose(pred.error_t_ha,pred.prediction_t_ha-pred[TARGET]),'Residual mismatch')
    score=metrics(pred[TARGET],pred.prediction_t_ha); recorded=read(run/'test_metrics.json')
    require(all(np.isclose(score[k],recorded[k],rtol=1e-11,atol=1e-11) for k in score),'Recorded metrics mismatch')
    print(json.dumps({'split_counts':split.split.value_counts().to_dict(),'supported_counts':membership.split.value_counts().to_dict(),'metrics':score,'selected':winner['name']},indent=2))
    if parity:
        from service import load_candidate, predict
        bundle,_=load_candidate(run/'export')
        for _,row in pred.iloc[np.linspace(0,len(pred)-1,12,dtype=int)].iterrows():
            request={k:row[k] for k in KEY}|{'year':int(row.year)}
            require(np.isclose(predict(bundle,request),row.prediction_t_ha,rtol=1e-5,atol=1e-7),'Export parity mismatch')
        print('12 stored held-out reference rows matched export; no full held-out inference rerun.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--parity',action='store_true')
    verify(parser.parse_args().parity)
