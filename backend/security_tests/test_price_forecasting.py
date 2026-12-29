"""Database-independent M06 RBAC, safe transport and fail-closed contracts."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
import httpx
import pytest
from fastapi import HTTPException

from app.core.constants import UserRole
from app.core.dependencies import get_current_user, get_db
from app.main import app
from app.routers import price_forecasting as route
from app.routers.rate_limits import limit_predictions
from app.schemas.price_forecasting import Metadata, Support, History, ForecastResponse, UNIT, PROVENANCE, LIMITATION

SID='a'*64
BASE='/api/v1/price-forecasting'
META={'forecast_status':'unavailable','history_available':False,'history_cutoff':None,'forecast_cutoff':None,'model_version':None,'unit':UNIT,'provenance':PROVENANCE,'limitations':LIMITATION,'horizons':[7,14,28]}
RESULT={'series_id':SID,'horizon_days':7,'origin':'2026-01-04','target_week':'2026-01-11','last_observation_week':'2025-12-28','forecast_price':1234,'candidate':'last_observed','unit':UNIT,'model_version':'2.0.0-research','provenance':PROVENANCE,'limitations':LIMITATION}
@pytest.fixture
def stubs(monkeypatch):
    user=SimpleNamespace(role=UserRole.FARMER)
    db=AsyncMock()
    async def rate():pass
    deps={get_current_user:lambda:user,get_db:lambda:db,limit_predictions:rate}
    app.dependency_overrides.update(deps)
    stub=AsyncMock(return_value=Metadata.model_validate(META))
    monkeypatch.setattr(route,'call',stub)
    yield user,stub,db
    for dep in deps:app.dependency_overrides.pop(dep,None)

def client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test')

@pytest.mark.asyncio
@pytest.mark.parametrize('role,status',[(UserRole.FARMER,200),(UserRole.BUYER,403),(UserRole.ADMIN,403),(None,401)])
@pytest.mark.parametrize('path,method,payload,schema',[
    ('/metadata','GET',None,Metadata.model_validate(META)),
    ('/support','GET',None,Support(series=[],forecast_support={})),
    ('/history?series_id='+SID,'GET',None,History(series_id=SID,unit=UNIT,source_cutoff='2024-12-29',points=[])),
    ('','POST',{'series_id':SID,'horizon_days':7},ForecastResponse.model_validate(RESULT)),
])
async def test_rbac(stubs,role,status,path,method,payload,schema):
    user,stub,db=stubs
    stub.return_value=schema
    if role is None: app.dependency_overrides.pop(get_current_user)
    else: user.role=role
    async with client() as c:
        r=await c.request(method,BASE+path,**({'json':payload} if payload else {}))
    assert r.status_code==status
    if status==200:
        assert r.headers['cache-control']=='no-store'
        stub.assert_awaited_once()
    else:
        stub.assert_not_awaited()
    db.execute.assert_not_awaited()

@pytest.mark.asyncio
async def test_invalid_and_mismatched_or_unavailable(stubs):
    _,stub,_=stubs
    async with client() as c:
        assert (await c.post(BASE,json={'series_id':SID,'horizon_days':'7'})).status_code==422
        stub.assert_not_awaited()
        stub.return_value=ForecastResponse.model_validate(RESULT|{'series_id':'b'*64})
        assert (await c.post(BASE,json={'series_id':SID,'horizon_days':7})).status_code==502
        stub.side_effect=HTTPException(503,'Unavailable')
        assert (await c.post(BASE,json={'series_id':SID,'horizon_days':7})).status_code==503

@pytest.mark.asyncio
@pytest.mark.parametrize('kind,status',[('valid',200),('unavailable',503),('invalid',502),('unsupported',422),('oversize',502),('redirect',502)])
async def test_bounded_upstream(kind,status):
    def handler(request):
        assert request.url.path=='/metadata'
        if kind=='valid':return httpx.Response(200,json=META)
        if kind=='unavailable':return httpx.Response(503)
        if kind=='unsupported':return httpx.Response(422)
        if kind=='redirect':return httpx.Response(302,headers={'Location':'http://untrusted.test'})
        if kind=='oversize':return httpx.Response(200,content=b'x'*524289)
        return httpx.Response(200,json={'bad':'response'})
    if status==200:
        assert (await route.call('GET','/metadata',Metadata,transport=httpx.MockTransport(handler))).forecast_status=='unavailable'
    else:
        with pytest.raises(HTTPException) as exc:await route.call('GET','/metadata',Metadata,transport=httpx.MockTransport(handler))
        assert exc.value.status_code==status
