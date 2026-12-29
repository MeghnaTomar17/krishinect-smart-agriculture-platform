from pathlib import Path
import sys
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import service

PAYLOAD={'state':'state','district':'district','crop':'rice','season':'kharif','year':2020}


def test_missing_and_tampered_export_fail_closed(tmp_path):
    with pytest.raises(FileNotFoundError):
        service.load_candidate(tmp_path)
    (tmp_path/'yield_pipeline.joblib').write_bytes(b'not a pickle')
    with pytest.raises(ValueError,match='digest'):
        service.load_candidate(tmp_path)


def test_unready_http(monkeypatch,tmp_path):
    monkeypatch.setenv('M04_ARTIFACT_DIR',str(tmp_path))
    with TestClient(service.app) as client:
        assert client.get('/health').json()=={'status':'ok','ready':False}
        assert client.get('/health/ready').status_code==503
        assert client.post('/predict',json=PAYLOAD).status_code==503


def test_contract_and_unsupported_request(monkeypatch):
    model=MagicMock(); model.predict.return_value=[2.5]
    bundle={'history':{('state','district','rice','kharif'):[(2010,1),(2011,2),(2012,3)]},'train_end':2016,'max_year':2022,'model':model}
    meta={'version':'fixture','scope':'historical regional','limitations':['not farm-level']}
    monkeypatch.setattr(service,'load_candidate',lambda _: (bundle,meta))
    with TestClient(service.app) as client:
        assert client.get('/health/ready').status_code==200
        initial=client.get('/support').json()
        assert initial['states']==['state'] and initial['years']==[] and initial['matching_combinations']==1
        options=client.get('/support',params={k:PAYLOAD[k] for k in ('state','district','crop','season')}).json()
        assert options['districts']==['district'] and options['crops']==['rice'] and options['seasons']==['kharif']
        assert options['years']==list(range(2017,2023)) and options['matching_combinations']==1
        assert client.get('/support',params={'district':'district'}).status_code==422
        assert client.get('/support',params={'state':'unknown'}).json()['matching_combinations']==0
        response=client.post('/predict',json=PAYLOAD)
        assert response.status_code==200 and response.json()['estimated_yield_t_ha']==2.5
        assert response.json()['prediction_interval'] is None
        for change in [{'crop':'unknown'},{'year':2026},{'year':'2020'},{'area':10}]:
            assert client.post('/predict',json=PAYLOAD|change).status_code==422
