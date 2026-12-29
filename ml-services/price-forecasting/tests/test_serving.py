"""Serving tests use explicit synthetic fixtures; no actual held-out predictions."""
import hashlib
import json
from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from api import create_app,HISTORY_SHA,V21_SELECTION_SHA,V21_RUN_SHA,FINAL_FLAGS
from serving_contract import ForecastArtifact

SID='a'*64

def write(path, data):
    raw=json.dumps(data).encode()
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()

@pytest.fixture
def artifacts(tmp_path):
    hp=tmp_path/'history.json'; fp=tmp_path/'forecast.json'
    history={'source_cutoff':'2024-12-29','series':[{'series_id':SID,'state':'Maharashtra','district':'Test','market':'Test','commodity':'Wheat','commodity_code':'1','variety':'Other','grade':'FAQ','points':[{'week':'2024-12-29','price':100.0,'reporting_days':3}]}]}
    forecasts=[{'series_id':SID,'horizon_days':h,'origin':'2026-01-04','target_week':d,'last_observation_week':'2025-12-28','forecast_price':101.0,'candidate':'last_observed'} for h,d in [(7,'2026-01-11'),(14,'2026-01-18'),(28,'2026-02-01')]]
    forecast={'model_version':'2.0.0-research','status':'qualified_private_historical_snapshot','selection_sha256':V21_SELECTION_SHA,'holdout_sha256':'c'*64,'source_cutoff':'2025-12-28','forecasts':forecasts}
    forecast_sha=write(fp,forecast)
    evaluation={'snapshot_count':3,'results':{str(h):{'winner':'last_observed','qualified':True,'flags':{k:True for k in FINAL_FLAGS}} for h in (1,2,4)}}
    started={'selection':V21_RUN_SHA,'holdout':forecast['holdout_sha256']}
    complete={'status':'evaluation completed, inspect gates before promotion','sha256':{'forecast-v2.json':forecast_sha,'evaluation.json':write(tmp_path/'evaluation.json',evaluation),'STARTED.json':write(tmp_path/'STARTED.json',started)}}
    return {'history_path':hp,'history_sha':write(hp,history),'forecast_path':fp,'forecast_sha':forecast_sha,'final_complete_sha':write(tmp_path/'COMPLETE.json',complete)},forecast

def test_disabled_by_default(artifacts):
    cfg,_=artifacts
    with TestClient(create_app(**cfg)) as c:
        assert c.get('/health').status_code==200
        assert c.get('/health/ready').status_code==503
        assert not c.get('/metadata').json()['history_available']
        assert c.get('/support').json()['series']==[]
        assert c.post('/predict',json={'series_id':SID,'horizon_days':7}).status_code==503

def test_pinned_actual_history():
    path=Path(__file__).resolve().parents[1]/'artifacts/history-v1.json'
    if not path.exists(): pytest.skip('Ignored historical artifact not present; build_history.py produces it')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HISTORY_SHA
    with TestClient(create_app(private_research=True)) as c:
        assert c.get('/health/ready').status_code==503
        s=c.get('/support').json()['series']
        assert len(s)==50
        h=[c.get('/history',params={'series_id':x['series_id']}).json() for x in s]
        assert sum(len(x['points']) for x in h)==6563
        assert all(x['unit']=='INR/quintal' and x['source_cutoff']=='2024-12-29' for x in h)
        assert c.post('/predict',json={'series_id':s[0]['series_id'],'horizon_days':7}).status_code==503

@pytest.mark.parametrize('h',[7,14,28])
def test_qualified_snapshot(artifacts,h):
    cfg,_=artifacts
    with TestClient(create_app(private_research=True,**cfg)) as c:
        assert c.get('/health/ready').status_code==200
        assert c.get('/support').json()['forecast_support'][SID]==[7,14,28]
        r=c.post('/predict',json={'series_id':SID,'horizon_days':h})
        assert r.status_code==200 and r.json()['horizon_days']==h
        assert r.json()['prediction_interval'] is None
        assert r.json()==c.post('/predict',json={'series_id':SID,'horizon_days':h}).json()

@pytest.mark.parametrize('payload',[{'series_id':SID,'horizon_days':'7'},{'series_id':SID,'horizon_days':1},{'series_id':'bad','horizon_days':7},{'series_id':SID,'horizon_days':7,'price':100},{'series_id':SID,'horizon_days':True}])
def test_invalid_request(artifacts,payload):
    cfg,_=artifacts
    with TestClient(create_app(private_research=True,**cfg)) as c:
        assert c.post('/predict',json=payload).status_code==422

def test_tampered_forecast_preserves_history(artifacts):
    cfg,_=artifacts
    cfg['forecast_path'].write_text('{}')
    with TestClient(create_app(private_research=True,**cfg)) as c:
        assert c.get('/health/ready').status_code==503
        assert c.get('/history',params={'series_id':SID}).status_code==200
        assert c.post('/predict',json={'series_id':SID,'horizon_days':7}).status_code==503

def test_snapshot_without_completed_evaluation_stays_unavailable(artifacts):
    cfg,_=artifacts
    cfg.pop('final_complete_sha')
    with TestClient(create_app(private_research=True,**cfg)) as c:
        assert c.get('/health/ready').status_code==503
        assert c.get('/metadata').json()['forecast_status']=='unavailable'
        assert c.get('/support').json()['forecast_support'][SID]==[]
        assert c.get('/history',params={'series_id':SID}).status_code==200
        assert c.post('/predict',json={'series_id':SID,'horizon_days':7}).status_code==503

@pytest.mark.parametrize('defect',['failed_gate','wrong_holdout','wrong_run','tampered_evaluation','malformed_digest'])
def test_final_evaluation_proof_fails_closed(artifacts,defect):
    cfg,_=artifacts
    directory=cfg['forecast_path'].parent
    complete_path=directory/'COMPLETE.json'
    complete=json.loads(complete_path.read_text())
    if defect=='failed_gate':
        p=directory/'evaluation.json'; d=json.loads(p.read_text()); d['results']['1']['flags']['mase_at_most_one']=False
        complete['sha256']['evaluation.json']=write(p,d)
    elif defect in ('wrong_holdout','wrong_run'):
        p=directory/'STARTED.json'; d=json.loads(p.read_text()); d['holdout' if defect=='wrong_holdout' else 'selection']='d'*64
        complete['sha256']['STARTED.json']=write(p,d)
    elif defect=='tampered_evaluation':
        (directory/'evaluation.json').write_text('{}')
    else:
        complete['sha256']['evaluation.json']=123
    cfg['final_complete_sha']=write(complete_path,complete)
    with TestClient(create_app(private_research=True,**cfg)) as c:
        assert c.get('/health/ready').status_code==503
        assert c.get('/metadata').json()['forecast_status']=='unavailable'
        assert c.post('/predict',json={'series_id':SID,'horizon_days':7}).status_code==503

def test_wrong_dates_and_unknown_series(artifacts):
    cfg,forecast=artifacts
    with TestClient(create_app(private_research=True,**cfg)) as c:
        assert c.post('/predict',json={'series_id':'d'*64,'horizon_days':7}).status_code==422
        assert c.get('/history',params={'series_id':'d'*64}).status_code==422
    forecast['forecasts'][0]['target_week']='2026-01-12'
    with pytest.raises(ValueError):
        ForecastArtifact.model_validate(forecast)

def test_missing_history_blocks_snapshot(artifacts):
    cfg,_=artifacts
    cfg['history_path'].unlink()
    with TestClient(create_app(private_research=True,**cfg)) as c:
        assert c.get('/health/ready').status_code==503
        assert c.get('/history',params={'series_id':SID}).status_code==503

def test_contract_matches_gateway():
    root=Path(__file__).resolve().parents[3]
    assert (root/'backend/app/schemas/price_forecasting.py').read_bytes()==(root/'ml-services/price-forecasting/src/serving_contract.py').read_bytes()
