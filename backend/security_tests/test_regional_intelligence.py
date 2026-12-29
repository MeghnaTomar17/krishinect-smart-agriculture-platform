"""M04/M05 gateway security and contract tests, no database."""
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock
import httpx
import pytest
from app.core.constants import UserRole
from app.core.dependencies import get_current_user,get_db
from app.main import app
from app.routers import regional_intelligence as route
from app.routers.rate_limits import limit_predictions
from app.schemas.regional_intelligence import YieldResponse,MoistureResponse,YieldSupport,YIELD_SCOPE,YIELD_LIMITATIONS,MOISTURE_SCOPE,MOISTURE_LIMITATIONS
from app.ai_modules.regional_intelligence import IntelligenceClient,IntelligenceUnavailable,IntelligenceInvalidResponse,IntelligenceUnsupported

YP='/api/v1/yield-prediction';MP='/api/v1/irrigation-intelligence'
YIN={'state':'punjab','district':'amritsar','crop':'wheat','season':'rabi','year':2020}
MIN={'origin_day_vwc_50cm_percent':23.5,'measured_scope_confirmed':True}
YOUT={'estimated_yield_t_ha':3.5,'unit':'tonnes/hectare','model_version':'1.0.0-candidate','scope':YIELD_SCOPE,'prediction_interval':None,'limitations':YIELD_LIMITATIONS}
MOUT={'estimated_next_day_vwc_50cm_percent':23.5,'unit':'VWC percent','model_version':'3.0.0','candidate':'persistence','candidate_type':'deterministic_untrained_baseline','trained_ml':False,'scope':MOISTURE_SCOPE,'prediction_interval':None,'limitations':MOISTURE_LIMITATIONS}
SUPPORT={'states':['punjab'],'districts':[],'crops':[],'seasons':[],'years':[],'matching_combinations':7500,'model_version':'1.0.0-candidate'}
@pytest.fixture
def stubs(monkeypatch):
    user=SimpleNamespace(id=uuid.uuid4(),role=UserRole.FARMER); db=AsyncMock(); y=SimpleNamespace(call=AsyncMock(return_value=YieldResponse.model_validate(YOUT)));m=SimpleNamespace(call=AsyncMock(return_value=MoistureResponse.model_validate(MOUT)))
    async def rate():pass
    deps={get_db:lambda:db,get_current_user:lambda:user,limit_predictions:rate,route.yield_client:lambda:y,route.moisture_client:lambda:m}
    app.dependency_overrides.update(deps)
    record=AsyncMock();link=AsyncMock();monkeypatch.setattr(route,'record_prediction',record);monkeypatch.setattr(route,'check_link',link);monkeypatch.setattr(route,'get_farmer_for_user',AsyncMock())
    yield user,y,m,record,link
    for dep in deps:app.dependency_overrides.pop(dep,None)

def client():return httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test')
@pytest.mark.asyncio
@pytest.mark.parametrize('role,status',[(UserRole.FARMER,200),(UserRole.BUYER,403),(UserRole.ADMIN,403),(None,401)])
@pytest.mark.parametrize('url,payload,index',[(YP,YIN,1),(MP,MIN,2)])
async def test_role_and_contract(stubs,role,status,url,payload,index):
    if role is None:app.dependency_overrides.pop(get_current_user)
    else:stubs[0].role=role
    async with client() as c:r=await c.post(url,json=payload)
    assert r.status_code==status
    if status==200:
        stubs[index].call.assert_awaited_once();stubs[3].assert_awaited_once();assert r.headers['cache-control']=='no-store'
        if index==2:assert stubs[index].call.call_args.kwargs['json']=={'origin_day_vwc_50cm_percent':23.5}
    else:stubs[index].call.assert_not_awaited();stubs[3].assert_not_awaited()

@pytest.mark.asyncio
@pytest.mark.parametrize('url,payload',[(YP,YIN|{'year':2026}),(YP,YIN|{'year':'2020'}),(YP,YIN|{'crop':''}),(MP,MIN|{'origin_day_vwc_50cm_percent':101}),(MP,MIN|{'origin_day_vwc_50cm_percent':'23'}),(MP,MIN|{'origin_day_vwc_50cm_percent':True}),(MP,MIN|{'measured_scope_confirmed':False}),(MP,MIN|{'depth':30})])
async def test_invalid(stubs,url,payload):
    async with client() as c:r=await c.post(url,json=payload)
    assert r.status_code==422;stubs[1].call.assert_not_awaited();stubs[2].call.assert_not_awaited();stubs[3].assert_not_awaited()

@pytest.mark.asyncio
@pytest.mark.parametrize('error,status',[(IntelligenceUnavailable(),503),(IntelligenceInvalidResponse(),502),(IntelligenceUnsupported(),422)])
async def test_upstream_failures(stubs,error,status):
    stubs[1].call.side_effect=error
    async with client() as c:r=await c.post(YP,json=YIN)
    assert r.status_code==status;stubs[3].assert_not_awaited()

@pytest.mark.asyncio
async def test_moisture_requires_exact_persistence(stubs):
    stubs[2].call.return_value=MoistureResponse.model_validate(MOUT|{'estimated_next_day_vwc_50cm_percent':25})
    async with client() as c:r=await c.post(MP,json=MIN)
    assert r.status_code==502;stubs[3].assert_not_awaited()

@pytest.mark.asyncio
async def test_support_scope_and_role(stubs):
    stubs[1].call.return_value=YieldSupport.model_validate(SUPPORT)
    async with client() as c:
        assert (await c.get(YP+'/support')).status_code==200
        assert (await c.get(YP+'/support',params={'district':'foo'})).status_code==422
        stubs[0].role=UserRole.BUYER;assert (await c.get(YP+'/support')).status_code==403
    stubs[1].call.assert_awaited_once();stubs[3].assert_not_awaited()

@pytest.mark.asyncio
@pytest.mark.parametrize('change',['valid','wrong_version','bad_scope','oversize','unready'])
async def test_real_adapter_boundary(change):
    def handler(request):
        if request.url.path=='/health/ready':return httpx.Response(503 if change=='unready' else 200,json={'status':'ready','model_version':'1.0.0-candidate'})
        if change=='oversize':return httpx.Response(200,content=b'x'*262145)
        return httpx.Response(200,json=YOUT|({'model_version':'wrong'} if change=='wrong_version' else {'scope':'wrong'} if change=='bad_scope' else {}))
    c=IntelligenceClient('http://test','1.0.0-candidate',httpx.MockTransport(handler))
    if change=='valid':assert (await c.call('POST','/predict',YieldResponse,json=YIN)).estimated_yield_t_ha==3.5
    else:
        with pytest.raises(IntelligenceUnavailable if change=='unready' else IntelligenceInvalidResponse):await c.call('POST','/predict',YieldResponse,json=YIN)
