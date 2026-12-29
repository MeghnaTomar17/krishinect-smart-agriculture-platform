from pathlib import Path
import json
import shutil
import sys

import pytest
from fastapi.testclient import TestClient
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import service

INPUT=service.INPUT
OUTPUT=service.OUTPUT


def copy_artifacts(path):
    for name in service.PINNED:
        shutil.copyfile(service.DEFAULT_EXPORT/name,path/name)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv('M05_ARTIFACT_DIR',raising=False)
    with TestClient(service.app) as c:
        yield c


def test_health_metadata_and_readiness(client):
    assert client.get('/health').json()=={'status':'ok','ready':True}
    assert client.get('/health/ready').json()=={'status':'ready','model_version':'3.0.0','candidate':'persistence'}
    m=client.get('/metadata').json();assert m['metrics']['n']==537 and m['trained_ml'] is False and m['inference_reference_count']==12
    assert m['metrics']['mae']==pytest.approx(.3814847144614525) and m['calibrated_interval'] is None
    assert m['candidate_type']=='deterministic_untrained_baseline' and 'Berambadi' in m['scope']


@pytest.mark.parametrize('value',[0,100,14.5,0.00001,99.99999,32])
def test_valid_boundaries(client,value):
    r=client.post('/predict',json={INPUT:value});assert r.status_code==200
    data=r.json();assert data[OUTPUT]==value and data['unit']=='VWC percent' and data['model_version']=='3.0.0'
    assert data['trained_ml'] is False and data['prediction_interval'] is None and data['candidate']=='persistence'
    assert any('irrigation' in x for x in data['limitations'])


@pytest.mark.parametrize('payload',[{}, {INPUT:-.001}, {INPUT:100.001},{INPUT:True},{INPUT:False},{INPUT:'20'},{INPUT:None},{INPUT:[]},{INPUT:{}},{INPUT:20,'depth_cm':5},{INPUT:20,'site':'unknown'},{'rainfall':5},[20],None])
def test_invalid_payloads(client,payload):
    r=client.post('/predict',json=payload);assert r.status_code==422 and OUTPUT not in r.json()


@pytest.mark.parametrize('body',['{"origin_day_vwc_50cm_percent":NaN}','{"origin_day_vwc_50cm_percent":Infinity}','{"origin_day_vwc_50cm_percent":-Infinity}','{"origin_day_vwc_50cm_percent":1e999}','{"origin_day_vwc_50cm_percent":'])
def test_invalid_json_and_nonfinite(client,body):
    r=client.post('/predict',content=body,headers={'Content-Type':'application/json'});assert r.status_code==422


def test_all_exported_reference_predictions(client):
    refs=json.loads((service.DEFAULT_EXPORT/'reference_predictions.json').read_text())['probes'];assert len(refs)==12
    for p in refs:
        r=client.post('/predict',json={INPUT:p[INPUT]});assert r.status_code==200 and r.json()[OUTPUT]==p[OUTPUT]


def test_deterministic_repeat(client):
    responses=[client.post('/predict',json={INPUT:17.25}).json() for _ in range(5)]
    assert all(r==responses[0] for r in responses)


@pytest.mark.parametrize('name',list(service.PINNED))
def test_missing_artifact(name,tmp_path):
    copy_artifacts(tmp_path);(tmp_path/name).unlink()
    with pytest.raises(FileNotFoundError):service.load_candidate(tmp_path)


@pytest.mark.parametrize('name',list(service.PINNED))
def test_tampered_artifact(name,tmp_path):
    copy_artifacts(tmp_path)
    with (tmp_path/name).open('ab') as f:f.write(b'\n')
    with pytest.raises(ValueError,match='digest'):service.load_candidate(tmp_path)


@pytest.mark.parametrize('tampered',[False,True])
def test_failed_startup_unready(monkeypatch,tmp_path,tampered):
    if tampered:
        copy_artifacts(tmp_path);(tmp_path/'export.json').write_text('{}')
    monkeypatch.setenv('M05_ARTIFACT_DIR',str(tmp_path))
    with TestClient(service.app) as c:
        assert c.get('/health').json()=={'status':'ok','ready':False}
        assert c.get('/health/ready').status_code==503 and c.get('/metadata').status_code==503
        assert c.post('/predict',json={INPUT:20}).status_code==503
        assert c.post('/predict',json={INPUT:'20'}).status_code==422


def test_serving_only_files_no_training_libraries(tmp_path,monkeypatch):
    copy_artifacts(tmp_path);monkeypatch.setenv('M05_ARTIFACT_DIR',str(tmp_path))
    with TestClient(service.app) as c:assert c.post('/predict',json={INPUT:23.5}).json()[OUTPUT]==23.5
    assert set(p.name for p in tmp_path.iterdir())==set(service.PINNED)
