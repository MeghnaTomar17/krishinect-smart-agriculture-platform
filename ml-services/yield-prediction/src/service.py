"""Internal M04 historical regional estimation service. Never train during startup."""
from contextlib import asynccontextmanager
from importlib.metadata import version
from pathlib import Path
import hashlib
import json
import logging
import math
import os

import joblib
from fastapi import FastAPI, HTTPException, Request, Query
from pydantic import BaseModel, ConfigDict, Field
from m04_data import FEATURES, prediction_row

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / 'experiments/des_1997_2023_v1/export'
PINNED = {
    'yield_pipeline.joblib': 'cfad0c720d311e6c5b6abccfaa6a735d0c2b3e602b3d91b492c3e02c47e6ecf8',
    'model_metadata.json': '2fbc295c170f0edede780b8a1da31fc37b0589ee8c9e26c05ca953fdfea0130c',
    'feature_schema.json': '124b7c88e90cd2f152f1824b31c076d7c2b08fa772d54cfac2b219b71397a495',
    'manifest.json': '0fd0c010be2812b26508db6e4696a089879c4eb7a5b1d648f0bf967bb5561b78',
}
DEPENDENCIES = {'scikit-learn': '1.6.1', 'numpy': '2.4.6', 'pandas': '2.2.3', 'joblib': '1.6.0'}


class YieldRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    state: str = Field(min_length=1, max_length=128)
    district: str = Field(min_length=1, max_length=128)
    crop: str = Field(min_length=1, max_length=128)
    season: str = Field(min_length=1, max_length=64)
    year: int = Field(strict=True, ge=2017, le=2022)


def load_candidate(directory: Path):
    # Only the independently pinned, owner-provided artifact is eligible;
    # a self-supplied manifest alone is not sufficient for pickle trust.
    for name, digest in PINNED.items():
        with (directory / name).open('rb') as fp:
            if hashlib.file_digest(fp, 'sha256').hexdigest() != digest:
                raise ValueError('Artifact digest mismatch')
    if any(version(pkg) != expected for pkg, expected in DEPENDENCIES.items()):
        raise RuntimeError('Serialized artifact dependency mismatch')
    meta = json.loads((directory / 'model_metadata.json').read_text(encoding='utf-8'))
    bundle = joblib.load(directory / 'yield_pipeline.joblib')
    if (bundle['features'] != FEATURES or meta['features'] != FEATURES
            or bundle['version'] != meta['version'] or bundle['train_end'] != 2016
            or bundle['max_year'] != 2022 or len(bundle['history']) != 7500):
        raise ValueError('Unexpected artifact contract')
    if tuple(bundle['model'].named_steps) != ('preprocessing', 'regressor'):
        raise ValueError('Unexpected fitted pipeline')
    if list(bundle['model'].feature_names_in_) != FEATURES:
        raise ValueError('Unexpected pipeline feature order')
    for history in bundle['history'].values():
        years = [year for year, _ in history]
        if len(years) < 3 or years != sorted(set(years)) or max(years) > 2016:
            raise ValueError('Invalid training history')
        if any(not math.isfinite(value) or value < 0 for _, value in history):
            raise ValueError('Invalid training history values')
    key = next(iter(bundle['history']))
    predict(bundle, dict(zip(('state','district','crop','season'), key)) | {'year': 2020})
    return bundle, meta


def predict(bundle, payload):
    row = prediction_row(bundle['history'], payload, bundle['train_end'], bundle['max_year'])
    values = bundle['model'].predict(row)
    if len(values) != 1 or not math.isfinite(float(values[0])):
        raise RuntimeError('Invalid model output')
    return max(0.0, float(values[0]))


@asynccontextmanager
async def lifespan(app):
    app.state.candidate = None
    try:
        app.state.candidate = load_candidate(Path(os.environ.get('M04_ARTIFACT_DIR', str(DEFAULT_EXPORT))))
    except Exception as error:
        logging.getLogger(__name__).warning('M04 unready (%s)', type(error).__name__)
    yield
    app.state.candidate = None


app = FastAPI(title='M04 Historical Regional Yield', lifespan=lifespan)


def candidate(request):
    value = getattr(request.app.state, 'candidate', None)
    if value is None:
        raise HTTPException(503, 'Verified M04 artifact unavailable')
    return value


@app.get('/health')
def health(request: Request):
    return {'status': 'ok', 'ready': getattr(request.app.state, 'candidate', None) is not None}


@app.get('/health/ready')
def ready(request: Request):
    _, meta = candidate(request)
    return {'status': 'ready', 'model_version': meta['version']}


@app.get('/metadata')
def metadata(request: Request):
    return candidate(request)[1]


@app.get('/support')
def supported_options(request: Request, state: str | None = Query(None,max_length=128),
                      district: str | None = Query(None,max_length=128),
                      crop: str | None = Query(None,max_length=128),
                      season: str | None = Query(None,max_length=64)):
    """Read-only cascading selectors from the already verified training-history keys."""
    import re
    bundle, meta = candidate(request)
    selected = [re.sub(r'\s+', ' ', x.strip()).casefold() if x is not None else None
                for x in (state,district,crop,season)]
    if any(selected[i] is not None and any(x is None for x in selected[:i]) for i in range(4)):
        raise HTTPException(422, 'Select state, district, crop and season in order')
    keys = list(bundle['history'])
    options = {}
    for i, name in enumerate(('states','districts','crops','seasons')):
        options[name] = sorted({key[i] for key in keys}) if i == 0 or all(x is not None for x in selected[:i]) else []
        if selected[i] is not None:
            keys = [key for key in keys if key[i] == selected[i]]
    return {**options,'years':list(range(bundle['train_end']+1,bundle['max_year']+1)) if keys and all(x is not None for x in selected) else [],
            'matching_combinations':len(keys),'model_version':meta['version']}


@app.post('/predict')
def estimate(payload: YieldRequest, request: Request):
    bundle, meta = candidate(request)
    try:
        result = predict(bundle, payload.model_dump())
    except ValueError:
        raise HTTPException(422, 'Unsupported crop, region, season or historical year') from None
    except Exception as error:
        logging.getLogger(__name__).warning('M04 inference failed (%s)', type(error).__name__)
        raise HTTPException(500, 'Yield estimation failed') from None
    return {'estimated_yield_t_ha': result, 'unit': 'tonnes/hectare', 'model_version': meta['version'],
            'scope': meta['scope'], 'prediction_interval': None, 'limitations': meta['limitations']}
