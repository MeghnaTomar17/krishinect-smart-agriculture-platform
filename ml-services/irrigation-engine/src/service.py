"""M05 internal persistence-based moisture estimation; no fitted-model runtime."""
from contextlib import asynccontextmanager
from pathlib import Path
import hashlib
import json
import logging
import math
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / 'experiments/v3-final-persistence'
MODEL_VERSION = '3.0.0'
INPUT = 'origin_day_vwc_50cm_percent'
OUTPUT = 'estimated_next_day_vwc_50cm_percent'
PINNED = {
    'export.json': '697ffc7d95740af155603d25baf0d828dade21c6a352633e3c8a42632b49404c',
    'reference_predictions.json': 'fe9c9ce6a0e5e3f306f47de7813d2b52743a041bc6c541a6063c5080a4ff9d30',
    'metadata.json': '670b2494e4c3b0b2b6de4102122ee2801bb2996621bcaa1ab4ff0ffff5414846',
    'artifact_manifest.json': '45746f50e1b20d0adf56ec8146cbd33c0ddf29b283c79b424f62936e09b5b1ee',
    'MODEL_CARD.md': 'b1b9fc963028acb5b07052d5851a6fb4a0d1895e4f1d8baaef209fe5db76eb45',
    'selection_freeze.json': '633d878bcc4ebf89f2aa6af2309766322b8c5accc41bae3b3bf1e5633644d753',
    'final.json': '79bf004041f4f403137e86e81237900db28e9379af1ceb004e6fac60f8460d38',
    'final_started.json': 'c735e9aa3ffdc4af903ff335bce16084d70ae4acfcfdb7b9fc34b046eb0d7b66',
}


class MoistureRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    origin_day_vwc_50cm_percent: float = Field(strict=True, ge=0, le=100,
        description='Measured origin-day mean VWC (%) at 50 cm, at least 72 valid 15-minute observations; original monitored site only.')


def predict(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100 or not math.isfinite(value):
        raise ValueError('Invalid measured moisture')
    return float(value)


def load_candidate(directory: Path):
    # Pin actual qualified bytes, including linkage to the completion/selection evidence.
    # No deserialization of joblib or loading datasets is needed for deterministic persistence.
    payload = {}
    for name, expected in PINNED.items():
        data = (directory / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('Artifact digest mismatch')
        if name.endswith('.json'):
            payload[name] = json.loads(data)
    export, meta = payload['export.json'], payload['metadata.json']
    manifest, final = payload['artifact_manifest.json'], payload['final.json']
    freeze, started = payload['selection_freeze.json'], payload['final_started.json']
    expected_export = {n: PINNED[n] for n in ('export.json','reference_predictions.json','metadata.json','MODEL_CARD.md','selection_freeze.json')}
    if (manifest['sha256'] != expected_export or manifest['candidate'] != 'persistence' or manifest['version'] != MODEL_VERSION
            or final['candidate'] != 'persistence' or final['metrics'] != meta['metrics'] or final['metrics']['n'] != 537
            or any(final['sha256'].get(n) != PINNED[n] for n in PINNED if n != 'final.json')
            or started != {'candidate':'persistence','selection_sha256':PINNED['selection_freeze.json']}
            or freeze['candidate'] != 'persistence' or freeze['holdout_count'] != 537 or freeze['version'] != MODEL_VERSION
            or meta['selection_sha256'] != PINNED['selection_freeze.json'] or meta['trained_ml'] is not False
            or meta['version'] != MODEL_VERSION or meta['candidate'] != 'persistence'
            or export['schema_version'] != 1 or export['candidate'] != 'persistence' or export['model_version'] != MODEL_VERSION
            or export['type'] != 'deterministic_untrained_baseline' or export['formula'] != f'prediction = {INPUT}'
            or export['input']['name'] != INPUT or export['input']['min'] != 0 or export['input']['max'] != 100
            or export['input']['unit'] != 'VWC percent' or export['output'] != OUTPUT or export['calibrated_interval'] is not None
            or export['scope'] != meta['scope'] or export['limitations'] != meta['limitations']):
        raise ValueError('Unexpected artifact contract')
    refs = payload['reference_predictions.json']
    if refs['candidate'] != 'persistence' or len(refs['probes']) != 12:
        raise ValueError('Unexpected reference set')
    for probe in refs['probes']:
        if predict(probe[INPUT]) != probe[OUTPUT]:
            raise ValueError('Reference parity mismatch')
    return {**meta, 'artifact_qualification': meta['qualification'], 'qualification': 'verified standalone artifact loaded',
            'candidate_type': export['type'], 'input': export['input'], 'output': export['output'], 'calibrated_interval': None,
            'inference_reference_count': len(refs['probes'])}


@asynccontextmanager
async def lifespan(app):
    app.state.candidate = None
    try:
        app.state.candidate = load_candidate(Path(os.environ.get('M05_ARTIFACT_DIR', str(DEFAULT_EXPORT))))
    except Exception as error:
        logging.getLogger(__name__).warning('M05 unready (%s)', type(error).__name__)
    yield
    app.state.candidate = None


app = FastAPI(title='M05 Measured Soil Moisture Persistence', lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # Avoid reflecting attacker-supplied values, including non-JSON finite values.
    return JSONResponse(status_code=422, content={'detail': 'Expected only a finite numeric origin_day_vwc_50cm_percent from 0 to 100'})


def candidate(request: Request):
    value = getattr(request.app.state, 'candidate', None)
    if value is None:
        raise HTTPException(503, 'Verified M05 artifact unavailable')
    return value


@app.get('/health')
def health(request: Request):
    return {'status':'ok','ready':getattr(request.app.state,'candidate',None) is not None}


@app.get('/health/ready')
def ready(request: Request):
    meta = candidate(request)
    return {'status':'ready','model_version':meta['version'],'candidate':meta['candidate']}


@app.get('/metadata')
def metadata(request: Request):
    return candidate(request)


@app.post('/predict')
def estimate(payload: MoistureRequest, request: Request):
    meta = candidate(request)
    return {OUTPUT:predict(payload.origin_day_vwc_50cm_percent),'unit':'VWC percent','model_version':meta['version'],
            'candidate':meta['candidate'],'candidate_type':meta['candidate_type'],'trained_ml':False,'scope':meta['scope'],
            'prediction_interval':None,'limitations':meta['limitations']}
