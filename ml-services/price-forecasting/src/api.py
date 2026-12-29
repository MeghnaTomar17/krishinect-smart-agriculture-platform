"""Fail-closed, private research-only snapshot service."""
import hashlib
import json
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from serving_contract import (ForecastArtifact, ForecastRequest, ForecastResponse, HistoryArtifact,
                              History, Metadata, Series, SeriesId, Support, UNIT, PROVENANCE, LIMITATION)

ROOT=Path(__file__).resolve().parents[1]
HISTORY_SHA='8bd030da3decf0b7e5736580e4ecd95f34da89d1238bee311e25e15e56255091'
V21_SELECTION_SHA='1cd3a51f624e4ff3929efa74a0439706208e3a807ece72babc4dae9903b13564'
V21_RUN_SHA='034b8fd25f88e73ea5154ccedeb17a9a73bf99e0af989c448ef6f1a44c556d84'
FINAL_FLAGS={'positive','mase_at_most_one','mae_no_worse_than_benchmarks','rmse_no_worse_than_benchmarks'}

def verified_bytes(path, expected):
    if not isinstance(expected,str) or len(expected)!=64: return None
    try:
        if path.stat().st_size>10_000_000: return None
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=expected: return None
        return data
    except OSError:
        return None

def load(path, expected, schema):
    try:
        data=verified_bytes(path,expected)
        return schema.model_validate_json(data) if data is not None else None
    except (OSError,ValidationError,ValueError):
        return None

def verified_object(path, expected):
    data=verified_bytes(path,expected)
    if data is None: return None
    try:
        obj=json.loads(data)
        return obj if isinstance(obj,dict) else None
    except (ValueError,UnicodeError):
        return None

def qualified_snapshot(path, forecast_sha, final_complete_sha):
    """A snapshot alone is not evidence that the one-shot evaluation passed."""
    if not final_complete_sha: return None
    completion=verified_object(path.parent/'COMPLETE.json',final_complete_sha)
    if not completion or completion.get('status')!='evaluation completed, inspect gates before promotion': return None
    hashes=completion.get('sha256')
    if not isinstance(hashes,dict) or hashes.get('forecast-v2.json')!=forecast_sha: return None
    evaluation=verified_object(path.parent/'evaluation.json',hashes.get('evaluation.json'))
    started=verified_object(path.parent/'STARTED.json',hashes.get('STARTED.json'))
    snapshot=load(path,forecast_sha,ForecastArtifact)
    if not evaluation or not started or not snapshot: return None
    if (snapshot.selection_sha256!=V21_SELECTION_SHA or started.get('selection')!=V21_RUN_SHA
            or started.get('holdout')!=snapshot.holdout_sha256
            or evaluation.get('snapshot_count')!=len(snapshot.forecasts)): return None
    results=evaluation.get('results')
    if not isinstance(results,dict) or set(results)!={'1','2','4'}: return None
    for item in snapshot.forecasts:
        result=results.get(str(item.horizon_days//7))
        if not isinstance(result,dict) or result.get('qualified') is not True: return None
        flags=result.get('flags')
        if not isinstance(flags,dict) or set(flags)!=FINAL_FLAGS or any(v is not True for v in flags.values()): return None
        if result.get('winner')!=item.candidate or item.candidate!='last_observed': return None
    return snapshot

def create_app(*, private_research=False, history_path=ROOT/'artifacts/history-v1.json',
               history_sha=HISTORY_SHA, forecast_path=ROOT/'artifacts/forecast-v2.json', forecast_sha=None,
               final_complete_sha=None):
    # Read only curated, checksum-pinned JSON. No arbitrary code deserialization.
    history=load(history_path,history_sha,HistoryArtifact) if private_research else None
    snapshot=qualified_snapshot(forecast_path,forecast_sha,final_complete_sha) if private_research else None
    series={s.series_id:s for s in history.series} if history else {}
    # Until an expanded historical support inventory is exported, only V1 series may serve.
    forecasts={(f.series_id,f.horizon_days):f for f in snapshot.forecasts if f.series_id in series} if snapshot else {}
    status='qualified_private_historical_snapshot' if forecasts else 'unavailable'
    app=FastAPI(title='KrishiNect M06 private historical price research')

    @app.get('/health')
    def health():
        return {'status':'healthy','forecast_status':status}

    @app.get('/health/ready')
    def readiness():
        return JSONResponse(status_code=200 if forecasts else 503,content={'status':'ready' if forecasts else 'unavailable','model_version':snapshot.model_version if forecasts else None})

    @app.get('/metadata',response_model=Metadata)
    def metadata():
        return Metadata(forecast_status=status,history_available=bool(history),history_cutoff=history.source_cutoff if history else None,forecast_cutoff=snapshot.source_cutoff if forecasts else None,model_version=snapshot.model_version if forecasts else None,unit=UNIT,provenance=PROVENANCE,limitations=LIMITATION,horizons=[7,14,28])

    @app.get('/support',response_model=Support)
    def support():
        return Support(series=[Series.model_validate(s.model_dump(exclude={'points'})) for s in series.values()],forecast_support={sid:sorted(h for h in (7,14,28) if (sid,h) in forecasts) for sid in series})

    @app.get('/history',response_model=History)
    def observed(series_id:SeriesId):
        if not history: raise HTTPException(503,'Historical research data unavailable')
        if series_id not in series: raise HTTPException(422,'Unsupported market series')
        return History(series_id=series_id,unit=UNIT,source_cutoff=history.source_cutoff,points=series[series_id].points)

    @app.post('/predict',response_model=ForecastResponse)
    def predict(request:ForecastRequest):
        if not forecasts: raise HTTPException(503,'Forecast qualification or artifact unavailable')
        row=forecasts.get((request.series_id,request.horizon_days))
        if not row: raise HTTPException(422,'Unsupported market or horizon')
        return ForecastResponse(**row.model_dump(),unit=UNIT,model_version=snapshot.model_version,provenance=PROVENANCE,limitations=LIMITATION)
    return app

app=create_app(private_research=os.getenv('M06_PRIVATE_RESEARCH')=='true',forecast_sha=os.getenv('M06_FORECAST_SHA256'),
               final_complete_sha=os.getenv('M06_FINAL_COMPLETE_SHA256'))
