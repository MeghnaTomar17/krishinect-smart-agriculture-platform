"""Farmer-only historical yield and measured-site moisture estimation gateways."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from app.core.config import get_settings
from app.core.dependencies import DbSession, RequireFarmer
from app.routers.rate_limits import limit_predictions
from app.schemas.regional_intelligence import YieldRequest,YieldResponse,YieldSupport,MoistureRequest,MoistureResponse
from app.ai_modules.regional_intelligence import IntelligenceClient,IntelligenceUnavailable,IntelligenceInvalidResponse,IntelligenceUnsupported
from app.services.prediction_history import PredictionLink,check_link,record_prediction,YIELD_PREDICTION,MOISTURE_ESTIMATION
from app.services.field_access import get_farmer_for_user

yield_router=APIRouter()
moisture_router=APIRouter()

def yield_client():return IntelligenceClient(get_settings().ML_YIELD_PREDICTION_URL,'1.0.0-candidate')
def moisture_client():return IntelligenceClient(get_settings().ML_IRRIGATION_ENGINE_URL,'3.0.0')

async def invoke(service,method,path,schema,**kwargs):
    try:return await service.call(method,path,schema,**kwargs)
    except IntelligenceUnavailable:raise HTTPException(503,'Intelligence service is unavailable') from None
    except IntelligenceUnsupported:raise HTTPException(422,'Unsupported qualified input combination') from None
    except IntelligenceInvalidResponse:raise HTTPException(502,'Intelligence service returned an invalid response') from None

@yield_router.get('/support',response_model=YieldSupport,dependencies=[Depends(limit_predictions)])
async def support(_farmer: RequireFarmer,response:Response, service: IntelligenceClient=Depends(yield_client),state: str|None=Query(None,max_length=128),district: str|None=Query(None,max_length=128),crop: str|None=Query(None,max_length=128),season: str|None=Query(None,max_length=64)):
    selected=[state,district,crop,season]
    if any(x is not None and (not x.strip() or any(y is None for y in selected[:i])) for i,x in enumerate(selected)):
        raise HTTPException(422,'Unsupported qualified input combination')
    result=await invoke(service,'GET','/support',YieldSupport,params={k:v for k,v in zip(('state','district','crop','season'),selected) if v is not None})
    response.headers['Cache-Control']='no-store';return result

@yield_router.post('',response_model=YieldResponse,dependencies=[Depends(limit_predictions)])
async def estimate_yield(payload:YieldRequest,_farmer:RequireFarmer,db:DbSession,response:Response,field_id:uuid.UUID|None=None,service:IntelligenceClient=Depends(yield_client)):
    await get_farmer_for_user(db,_farmer)
    link=PredictionLink(field_id=field_id);await check_link(db,_farmer,link);await db.commit()
    result=await invoke(service,'POST','/predict',YieldResponse,json=payload.model_dump())
    await record_prediction(db,_farmer,link,YIELD_PREDICTION,payload,result,response);response.headers['Cache-Control']='no-store';return result

@moisture_router.post('',response_model=MoistureResponse,dependencies=[Depends(limit_predictions)])
async def estimate_moisture(payload:MoistureRequest,_farmer:RequireFarmer,db:DbSession,response:Response,field_id:uuid.UUID|None=None,service:IntelligenceClient=Depends(moisture_client)):
    await get_farmer_for_user(db,_farmer)
    link=PredictionLink(field_id=field_id);await check_link(db,_farmer,link);await db.commit()
    result=await invoke(service,'POST','/predict',MoistureResponse,json={'origin_day_vwc_50cm_percent':payload.origin_day_vwc_50cm_percent})
    if result.estimated_next_day_vwc_50cm_percent!=payload.origin_day_vwc_50cm_percent:raise HTTPException(502,'Intelligence service returned an invalid response')
    await record_prediction(db,_farmer,link,MOISTURE_ESTIMATION,payload,result,response);response.headers['Cache-Control']='no-store';return result
