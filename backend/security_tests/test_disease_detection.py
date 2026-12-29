"""M03 boundary tests; never require a real database."""
import base64
import io
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from PIL import Image
from fastapi import HTTPException
from app.ai_modules.disease_detection.client import DiseaseDetectionClient, DiseaseUnavailable, DiseaseBadResponse
from app.ai_modules.disease_detection.class_contract import CLASSES
from app.core.constants import UserRole
from app.core.dependencies import get_current_user, get_db
from app.main import app
from app.routers import disease_detection as route
from app.routers.rate_limits import limit_predictions
from app.schemas.disease_detection import DiseaseResponse
from app.services.prediction_history import check_observation_location

URL='/api/v1/disease-detection'


def png(size=(8,8), mode='RGB'):
    b=io.BytesIO(); Image.new(mode,size).save(b,format='PNG');return b.getvalue()


def output(gradcam=False):
    ranked=[{'class_index':i,'class_label':CLASSES[i][0],'crop':CLASSES[i][1],'disease':CLASSES[i][2],'healthy':CLASSES[i][3],'confidence':score} for i,score in enumerate([.7,.2,.1])]
    return {'model_version':'1.0.0-candidate','prediction':ranked[0],'top_k':ranked,'confidence_calibrated':False,'limitations':['Not field-validated','Not calibrated','Only 38 supported crop/disease combinations','No real-world diagnosis guarantee'],'gradcam':{'media_type':'image/png','width':128,'height':128,'encoding':'base64','data':base64.b64encode(png((128,128),'L')).decode(),'description':'Relative model attention; not lesion localization or diagnosis.'} if gradcam else None}


@pytest.fixture
def setup(monkeypatch):
    user=SimpleNamespace(id=uuid.uuid4(),role=UserRole.FARMER);db=AsyncMock();service=SimpleNamespace(predict=AsyncMock(return_value=DiseaseResponse.model_validate(output())))
    async def rate(): pass
    app.dependency_overrides[get_db]=lambda:db;app.dependency_overrides[get_current_user]=lambda:user;app.dependency_overrides[limit_predictions]=rate;app.dependency_overrides[route.get_disease_client]=lambda:service
    link=AsyncMock();record=AsyncMock();monkeypatch.setattr(route,'check_link',link);monkeypatch.setattr(route,'record_prediction',record);monkeypatch.setattr(route,'get_farmer_for_user',AsyncMock())
    yield user,service,link,record
    for dep in (get_db,get_current_user,limit_predictions,route.get_disease_client):app.dependency_overrides.pop(dep,None)


@pytest.mark.asyncio
@pytest.mark.parametrize('role,status',[(UserRole.FARMER,200),(UserRole.BUYER,403),(UserRole.ADMIN,403)])
async def test_role_upload_and_history(setup,role,status):
    user,service,link,record=setup;user.role=role
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
        reply=await c.post(URL+'?include_gradcam=false',files={'file':('../../secret.png',png(),'application/octet-stream')},data={'latitude':'23','longitude':'77'})
    assert reply.status_code==status
    if status==200:
        service.predict.assert_awaited_once();record.assert_awaited_once();snapshot=record.call_args.args[4].model_dump();assert snapshot['latitude']==23 and snapshot['longitude']==77 and snapshot['image_format']=='PNG' and 'filename' not in snapshot;assert record.call_args.args[5].confidence==.7;assert 'gradcam' not in record.call_args.args[5].model_dump()
    else:service.predict.assert_not_awaited();record.assert_not_awaited()


@pytest.mark.asyncio
async def test_anonymous(setup):
    app.dependency_overrides.pop(get_current_user)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
        response=await c.post(URL,files={'file':('leaf.png',png())})
    assert response.status_code==401;setup[1].predict.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize('payload,data,status',[(b'not image',{},422),(b'x'*(5*1024*1024+1),{},413),(png(),{'latitude':'23'},422),(png(),{'latitude':'91','longitude':'77'},422),(png(),{'latitude':'nan','longitude':'77'},422),(png(),{'unknown':'x'},422)], ids=['bad-image','oversized','half-coordinate','out-of-range','nonfinite','unknown-field'])
async def test_invalid_upload(setup,payload,data,status):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
        response=await c.post(URL,files={'file':('leaf.png',payload,'image/png')},data=data)
    assert response.status_code==status;setup[1].predict.assert_not_awaited();setup[3].assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize('error,status',[(DiseaseUnavailable(),503),(DiseaseBadResponse(),502)])
async def test_failed_inference_no_history(setup,error,status):
    setup[1].predict.side_effect=error
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:response=await c.post(URL,files={'file':('leaf.png',png())})
    assert response.status_code==status;setup[3].assert_not_awaited()


def test_unsafe_image():
    with pytest.raises(HTTPException): route.inspect_image(png((4001,4000)))
    b=io.BytesIO();Image.new('RGB',(2,2)).save(b,format='GIF');
    with pytest.raises(HTTPException):route.inspect_image(b.getvalue())


@pytest.mark.asyncio
async def test_adapter_actual_contract_and_readiness():
    def handler(request):
        if request.url.path=='/health/ready':return httpx.Response(200,json={'status':'ready'})
        assert request.url.params['top_k']=='3' and request.url.params['include_gradcam']=='true';assert b'filename="leaf"' in request.read()
        return httpx.Response(200,json=output(True))
    client=DiseaseDetectionClient('http://test',httpx.MockTransport(handler));result=await client.predict(png(),'PNG',True);assert result.gradcam and result.prediction.confidence==.7


@pytest.mark.asyncio
@pytest.mark.parametrize('change',['bad_class','bad_version','bad_rank','bad_heatmap'])
async def test_adapter_rejects_invalid_upstream(change):
    value=output(True)
    if change=='bad_class':value['prediction']['crop']='unknown'
    if change=='bad_version':value['model_version']='unknown'
    if change=='bad_rank':value['top_k'].reverse()
    if change=='bad_heatmap':value['gradcam']['data']='invalid'
    def handler(r):return httpx.Response(200,json={'status':'ready'} if r.url.path=='/health/ready' else value)
    client=DiseaseDetectionClient('http://test',httpx.MockTransport(handler))
    with pytest.raises(DiseaseBadResponse):await client.predict(png(),'PNG',True)


@pytest.mark.asyncio
@pytest.mark.parametrize('kind,covered,ok',[('ST_Polygon',True,True),('ST_MultiPolygon',False,False),('ST_Point',True,False)])
async def test_spatial_rule(kind,covered,ok):
    db=AsyncMock();db.execute.return_value=SimpleNamespace(one=lambda:(kind,covered))
    if ok:await check_observation_location(db,uuid.uuid4(),(77,23))
    else:
        with pytest.raises(HTTPException) as exc:await check_observation_location(db,uuid.uuid4(),(77,23))
        assert exc.value.status_code==422
