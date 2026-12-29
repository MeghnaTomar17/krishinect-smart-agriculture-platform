"""Guarded disposable integration: exact M04/M05 persistence and ownership."""
import pytest
from app.main import app
from app.routers import regional_intelligence as route
from app.schemas.regional_intelligence import YieldResponse,MoistureResponse,YIELD_SCOPE,YIELD_LIMITATIONS,MOISTURE_SCOPE,MOISTURE_LIMITATIONS
from tests.helpers import square

@pytest.mark.asyncio
@pytest.mark.parametrize('module,path,payload,dep,response',[
 ('M04','yield-prediction',{'state':'punjab','district':'amritsar','crop':'wheat','season':'rabi','year':2020},route.yield_client,YieldResponse(estimated_yield_t_ha=3.5,unit='tonnes/hectare',model_version='1.0.0-candidate',scope=YIELD_SCOPE,prediction_interval=None,limitations=YIELD_LIMITATIONS)),
 ('M05','irrigation-intelligence',{'origin_day_vwc_50cm_percent':23.5,'measured_scope_confirmed':True},route.moisture_client,MoistureResponse(estimated_next_day_vwc_50cm_percent=23.5,unit='VWC percent',model_version='3.0.0',candidate='persistence',candidate_type='deterministic_untrained_baseline',trained_ml=False,scope=MOISTURE_SCOPE,prediction_interval=None,limitations=MOISTURE_LIMITATIONS)),
])
async def test_owned_history(client,farmer_auth,second_farmer_auth,module,path,payload,dep,response):
    from unittest.mock import AsyncMock
    from types import SimpleNamespace
    stub=SimpleNamespace(call=AsyncMock(return_value=response));app.dependency_overrides[dep]=lambda:stub
    try:
        owner,other=farmer_auth['headers'],second_farmer_auth['headers']; f=await client.post('/api/v1/fields',headers=owner,json={'name':f'{module} reference','geometry':square()});assert f.status_code==201;fid=f.json()['id']
        url=f'/api/v1/{path}'; denied=await client.post(url,headers=other,json=payload,params={'field_id':fid});assert denied.status_code==404;stub.call.assert_not_awaited()
        r=await client.post(url,headers=owner,json=payload,params={'field_id':fid});assert r.status_code==200 and r.headers['X-Prediction-History-Status']=='saved';rid=r.headers['X-Prediction-Record-Id']
        record=await client.get(f'/api/v1/predictions/{rid}',headers=owner);assert record.status_code==200;body=record.json();assert body['module_id']==module and body['field_id']==fid and body['input_snapshot']==payload and body['result']==response.model_dump(mode='json') and body['confidence'] is None
        assert (await client.get(f'/api/v1/predictions/{rid}',headers=other)).status_code==404
        history=await client.get('/api/v1/predictions',headers=owner,params={'field_id':fid,'module_id':module});assert history.status_code==200 and [row['id'] for row in history.json()['items']]==[rid]
        await client.post(f'/api/v1/fields/{fid}/archive',headers=owner);archived=await client.post(url,headers=owner,json=payload,params={'field_id':fid});assert archived.status_code==409;stub.call.assert_awaited_once()
    finally:app.dependency_overrides.pop(dep,None)
