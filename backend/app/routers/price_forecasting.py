"""Farmer-only M06 gateway; discovery is allowed even when forecasts are not ready."""
import asyncio
import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import ValidationError
from app.core.config import get_settings
from app.core.dependencies import RequireFarmer
from app.routers.rate_limits import limit_predictions
from app.schemas.price_forecasting import ForecastRequest, ForecastResponse, History, Metadata, SeriesId, Support

router=APIRouter()

async def call(method,path,schema,*,transport=None,**kwargs):
    base=get_settings().ML_PRICE_FORECASTING_URL
    if not base:
        raise HTTPException(503,'Price forecasting service unavailable')
    try:
        async with asyncio.timeout(15):
            async with httpx.AsyncClient(timeout=httpx.Timeout(10,connect=3),trust_env=False,follow_redirects=False,transport=transport) as client:
                async with client.stream(method,base.rstrip('/')+path,**kwargs) as response:
                    if response.status_code in (429,503):
                        raise HTTPException(503,'Price forecasting or historical research data unavailable')
                    if response.status_code==422:
                        raise HTTPException(422,'Unsupported market series or horizon')
                    if response.status_code!=200:
                        raise HTTPException(502,'Invalid price service response')
                    data=bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(data)+len(chunk)>512*1024:
                            raise HTTPException(502,'Price service response too large')
                        data.extend(chunk)
                    return schema.model_validate_json(data)
    except (httpx.RequestError,TimeoutError):
        raise HTTPException(503,'Price forecasting service unavailable') from None
    except (ValidationError,ValueError):
        raise HTTPException(502,'Invalid price service response') from None

@router.get('/metadata',response_model=Metadata)
async def metadata(_farmer:RequireFarmer,response:Response):
    response.headers['Cache-Control']='no-store'
    return await call('GET','/metadata',Metadata)

@router.get('/support',response_model=Support)
async def support(_farmer:RequireFarmer,response:Response):
    response.headers['Cache-Control']='no-store'
    return await call('GET','/support',Support)

@router.get('/history',response_model=History)
async def history(series_id:SeriesId,_farmer:RequireFarmer,response:Response):
    response.headers['Cache-Control']='no-store'
    result=await call('GET','/history',History,params={'series_id':series_id})
    if result.series_id!=series_id: raise HTTPException(502,'Invalid price history response')
    return result

@router.post('',response_model=ForecastResponse,dependencies=[Depends(limit_predictions)])
async def forecast(payload:ForecastRequest,_farmer:RequireFarmer,response:Response):
    response.headers['Cache-Control']='no-store'
    result=await call('POST','/predict',ForecastResponse,json=payload.model_dump())
    if result.series_id!=payload.series_id or result.horizon_days!=payload.horizon_days:
        raise HTTPException(502,'Invalid price forecast response')
    return result
