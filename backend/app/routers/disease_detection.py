"""Authenticated, in-memory bounded image relay. No user-provided filename retained."""
import asyncio
import io
import warnings
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import ValidationError
from PIL import Image
from starlette.datastructures import UploadFile
from starlette.requests import ClientDisconnect
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.config import get_settings
from app.core.dependencies import DbSession, RequireFarmer
from app.routers.rate_limits import limit_predictions
from app.schemas.disease_detection import DiseaseContext, DiseaseResponse, DiseaseHistoryResult, ImageSnapshot
from app.ai_modules.disease_detection.client import DiseaseDetectionClient, DiseaseUnavailable, DiseaseBadResponse, DiseaseInvalidImage
from app.services.field_access import get_farmer_for_user
from app.services.prediction_history import DISEASE_DETECTION, PredictionLink, check_link, record_prediction
from starlette.concurrency import run_in_threadpool

router=APIRouter()
MAX_FILE=5*1024*1024
MAX_BODY=MAX_FILE+64*1024
GATE=asyncio.Semaphore(4)


def get_disease_client(): return DiseaseDetectionClient(get_settings().ML_DISEASE_DETECTION_URL)


def inspect_image(data):
    try:
        if not data or len(data)>MAX_FILE: raise ValueError()
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as im:
                fmt=im.format; width,height=im.size
                if fmt not in ('JPEG','PNG','WEBP') or width*height>16_000_000 or getattr(im,'n_frames',1)!=1: raise ValueError()
                im.verify()
            with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as im: im.load()
        return fmt,width,height
    except Exception:
        raise HTTPException(422,'Uploaded file is not a valid supported image') from None


async def read_upload(request):
    if not request.headers.get('content-type','').lower().startswith('multipart/form-data;'):
        raise HTTPException(422,'Expected a multipart leaf image')
    body=bytearray()
    try:
        async with asyncio.timeout(15):
            async for chunk in request.stream():
                if len(body)+len(chunk)>MAX_BODY: raise HTTPException(413,'Image exceeds the configured upload size limit')
                body.extend(chunk)
        async def receive(): return {'type':'http.request','body':bytes(body),'more_body':False}
        bounded=Request(request.scope, receive)
        async with bounded.form(max_files=1,max_fields=3,max_part_size=1024) as form:
            if len(form.getlist('file'))!=1 or any(k not in {'file','field_id','latitude','longitude'} or len(form.getlist(k))!=1 for k in form):
                raise ValueError()
            image=form.get('file')
            if not isinstance(image,UploadFile): raise ValueError()
            data=await image.read(MAX_FILE+1)
            if len(data)>MAX_FILE: raise HTTPException(413,'Image exceeds the configured upload size limit')
            context=DiseaseContext.model_validate({k:v for k,v in form.items() if k!='file'})
        return data,context
    except (ValueError,ValidationError,ClientDisconnect,TimeoutError):
        raise HTTPException(422,'Invalid disease upload or location') from None
    except StarletteHTTPException as exc:
        if exc.status_code in (413,422): raise
        raise HTTPException(422,'Invalid disease upload or location') from None


@router.post('',response_model=DiseaseResponse,dependencies=[Depends(limit_predictions)],
             openapi_extra={'requestBody':{'required':True,'content':{'multipart/form-data':{'schema':{'type':'object','required':['file'],'properties':{'file':{'type':'string','format':'binary'},'field_id':{'type':'string','format':'uuid'},'latitude':{'type':'number'},'longitude':{'type':'number'}}}}}}})
async def detect(request: Request,response: Response, _farmer: RequireFarmer, db: DbSession, service: DiseaseDetectionClient=Depends(get_disease_client), include_gradcam: bool=True):
    if GATE.locked(): raise HTTPException(503,'Disease detection service is unavailable')
    async with GATE:
        data,context=await read_upload(request)
        fmt,width,height=await run_in_threadpool(inspect_image,data)
        # Coordinates are only user-supplied multipart metadata, never inferred from EXIF.
        await get_farmer_for_user(db,_farmer)
        location=(context.longitude,context.latitude) if context.latitude is not None else None
        link=PredictionLink(field_id=context.field_id, location=location)
        await check_link(db,_farmer,link)
        await db.commit()
        try:
            result=await service.predict(data,fmt,include_gradcam)
        except DiseaseUnavailable: raise HTTPException(503,'Disease detection service is unavailable') from None
        except DiseaseInvalidImage: raise HTTPException(422,'Uploaded file is not a valid supported image') from None
        except DiseaseBadResponse: raise HTTPException(502,'Disease detection service returned an invalid response') from None
        snapshot=ImageSnapshot(**context.model_dump(),image_format=fmt,width=width,height=height,byte_size=len(data))
        history=DiseaseHistoryResult(**result.model_dump(exclude={'gradcam'}),confidence=result.prediction.confidence)
        await record_prediction(db,_farmer,link,DISEASE_DETECTION,snapshot,history,response)
        response.headers['Cache-Control']='no-store'
        return result
