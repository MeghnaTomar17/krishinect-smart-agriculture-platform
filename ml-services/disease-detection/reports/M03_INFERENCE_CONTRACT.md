# M03 internal inference service and integration boundary

Run from the disease-detection module with the existing CPU Python environment:

```powershell
Set-Location ml-services/disease-detection
.\.venv\Scripts\python.exe -m pip install -r requirements-service.txt
.\.venv\Scripts\python.exe scripts/verify_m03_run.py experiments/cnn_v1/runs/continuation_from_run_20261216_153918
.\.venv\Scripts\python.exe -m pytest -q -rs tests/test_inference_service.py tests/test_m03_continuation.py
.\.venv\Scripts\python.exe -m uvicorn service:app --app-dir src --host 127.0.0.1 --port 8003 --workers 1 --limit-concurrency 8 --timeout-keep-alive 5
```

No retraining, database, external model download, or Google Drive dependency. Default model directory is the ignored continuation run's `export` directory; `M03_ARTIFACT_DIR` may point to an identical verified export. Do not expose the internal service directly to public users. A missing/corrupt or mismatched artifact fails readiness closed, while liveness remains available. CPU inference uses two Torch threads, one simultaneous model computation, at most four in-flight POST body buffers; excess returns 503. Use one worker unless memory and concurrency are separately reviewed. Deployment ingress must also enforce request timeout and body/rate limits.

| Endpoint | Contract |
|---|---|
| GET `/health` | Liveness plus `ready` boolean |
| GET `/health/ready` | 200 only after verified eager weights and TorchScript CPU probe; 503 otherwise |
| GET `/metadata` | Pinned metadata, provenance and limitations |
| GET `/classes` | 38 class indices, original label, crop, disease, healthy |
| POST `/predict?top_k=3&include_gradcam=false` | Multipart field `file`; JPEG/PNG/WebP, 5 MiB max file, 16 million pixel max, single frame; integer top_k 1-5. Returns version, best class and ranked alternatives with softmax confidence in [0,1], explicit uncalibrated flag and limitations. Optional Grad-CAM is a base64-encoded 128x128 grayscale PNG plus descriptive caveat. |

Input RGB is converted as in training (white background for transparency), direct Pillow bilinear 128x128, float32 CHW [0,1], exact train-only mean/std from verified preprocessing. Non-square field photos are resized directly; not evidence of robust field prediction. No logits or filenames are logged, no caller-controlled disk paths, no persistent upload storage. File contents, declared MIME and extension are not trusted; decoded format and bounds are checked. HTTP 413 oversized request/file, 422 invalid/unsupported image or parameters, 503 busy/unready, 500 generic inference failure. Service logs contain only event/module/error type and Grad-CAM requested flag, no submitted data.

Example from a separate local PowerShell terminal (use a real authorized validation image):

```powershell
Invoke-RestMethod http://127.0.0.1:8003/health/ready
Invoke-RestMethod http://127.0.0.1:8003/metadata
curl.exe --fail-with-body -F 'file=@C:\path\to\authorized-leaf.jpg' 'http://127.0.0.1:8003/predict?top_k=3&include_gradcam=true'
```

## Future R02/R08 only

R02 owns field identifiers, geometry, owner-scoped crop/observation history, location consent and timestamps. R08 owns the platform gateway adapter, farmer-only authenticated upload, resource-level ownership, validation and bounded relay, privacy-aware persistence (only reviewed metadata and optional image retention by policy), rate limits, UI upload/preview/error and confidence limitation states, and actual farmer/buyer/anonymous tests. Never use the service as the public RBAC boundary. Preserve all six ML modules, use real version/confidence and provide a text alternative for Grad-CAM. No backend, frontend, schema, shared auth or platform integration change in this checkpoint.

## Local verification evidence (27 December 2026 IST)

Full disease-detection suite: 41 passed, 1 CUDA-only skip, 6 warnings in 14.41s; zero failures. Focused service/continuation test run: 21 passed, 1 skipped (CUDA-only continuation on CPU), 6 dependency deprecation warnings; 13.59 s. Inference service alone contributed 16 passing cases, including actual frozen validation images (healthy and disease), CPU export parity, deterministic ranked outputs, Grad-CAM PNG, invalid/oversized/unsupported images and fail-closed missing/tampered artifacts. Existing local module Python 3.12.10 with its CPU PyTorch/Torchvision and appended root Python 3.12.10 site-packages for FastAPI/pytest; the requirements file records the service dependencies, but a clean independent install was not tested. In-process TestClient timings on a real validation image, ten calls per mode excluding one warmup: prediction median 16.40 ms, maximum 19.07 ms; with Grad-CAM median 28.30 ms, maximum 30.48 ms. Not a network/production load benchmark.
