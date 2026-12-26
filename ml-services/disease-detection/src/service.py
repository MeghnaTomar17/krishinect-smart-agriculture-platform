"""Internal standalone M03 HTTP service; the platform gateway owns user RBAC."""
import logging
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

import torch
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from starlette.responses import JSONResponse

from inference import DEFAULT_EXPORT, MAX_BYTES, DiseaseModel, InvalidImage

log = logging.getLogger('m03.inference')
MAX_REQUEST = MAX_BYTES + 64 * 1024


class LimitBody:
    """Bound actual request bytes before multipart parsing, including chunked requests."""
    def __init__(self, app):
        self.app = app
        self.active = 0

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] != 'POST':
            return await self.app(scope, receive, send)
        if self.active >= 4:
            return await JSONResponse({'detail': 'inference_busy'}, 503,
                                      headers={'Retry-After': '1'})(scope, receive, send)
        self.active += 1
        try:
            return await self.buffer_request(scope, receive, send)
        finally:
            self.active -= 1

    async def buffer_request(self, scope, receive, send):
        data = bytearray()
        while True:
            event = await receive()
            if event['type'] == 'http.disconnect':
                return
            if len(data) + len(event.get('body', b'')) > MAX_REQUEST:
                return await JSONResponse({'detail': 'request_too_large'}, 413)(scope, receive, send)
            data.extend(event.get('body', b''))
            if not event.get('more_body', False):
                break
        delivered = False

        async def bounded_receive():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {'type': 'http.request', 'body': bytes(data), 'more_body': False}

        return await self.app(scope, bounded_receive, send)


def create_app(artifact_dir: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        app.state.model = None
        try:
            torch.set_num_threads(2)
            app.state.model = DiseaseModel(artifact_dir or Path(os.getenv('M03_ARTIFACT_DIR', str(DEFAULT_EXPORT))))
            log.info('event=model_ready module=M03')
        except Exception as exc:
            log.error('event=model_unavailable module=M03 error_type=%s', type(exc).__name__)
        yield
        app.state.model = None

    app = FastAPI(title='KrishiNect M03 Plant Disease Detection', lifespan=lifespan)
    app.add_middleware(LimitBody)
    gate = threading.BoundedSemaphore(1)

    def loaded():
        model = getattr(app.state, 'model', None)
        if model is None:
            raise HTTPException(503, 'model_unavailable')
        return model

    @app.get('/health')
    def health():
        return {'status': 'ok', 'ready': getattr(app.state, 'model', None) is not None}

    @app.get('/health/ready')
    def readiness():
        loaded()
        return {'status': 'ready'}

    @app.get('/metadata')
    def metadata():
        return loaded().metadata

    @app.get('/classes')
    def classes():
        model = loaded()
        return {'classes': [model.label(i) for i in range(38)]}

    @app.post('/predict')
    def predict(file: UploadFile = File(...), top_k: int = Query(3, ge=1, le=5),
                include_gradcam: bool = False):
        model = loaded()
        if not gate.acquire(blocking=False):
            raise HTTPException(503, 'inference_busy', headers={'Retry-After': '1'})
        try:
            data = file.file.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise HTTPException(413, 'image_too_large')
            result = model.predict(data, top_k, include_gradcam)
            log.info('event=prediction_completed module=M03 gradcam=%s', include_gradcam)
            return result
        except InvalidImage as exc:
            raise HTTPException(422, str(exc)) from None
        except HTTPException:
            raise
        except Exception as exc:
            log.error('event=prediction_failed module=M03 error_type=%s', type(exc).__name__)
            raise HTTPException(500, 'inference_failed') from None
        finally:
            gate.release()

    return app


app = create_app()
