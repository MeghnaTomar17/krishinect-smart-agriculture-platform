"""One loopback-only local release runner; never migrates, seeds or transfers a database."""
import argparse
import getpass
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from local_release_db import ROOT, BACKEND, HEAD, configured_url, digest, require_reconciled, snapshot

ML = ROOT / "ml-services"
PYTHON = ROOT / ".venv/Scripts/python.exe"
FRONTEND = ROOT / "frontend"
ORIGIN = "http://127.0.0.1:5173"
SERVICE_NAMES = ("crop-recommendation", "fertilizer-recommendation", "disease-detection",
                 "yield-prediction", "irrigation-engine", "price-forecasting")
ENV_NAMES = {"SYSTEMROOT", "WINDIR", "COMSPEC", "PATH", "PATHEXT", "TEMP", "TMP", "HOME",
             "USERPROFILE", "LOCALAPPDATA", "APPDATA", "PROGRAMDATA", "PROGRAMFILES",
             "PROGRAMFILES(X86)", "SYSTEMDRIVE", "COMMONPROGRAMFILES"}
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def base_env():
    # Do not propagate backend, provider, test, model override or cloud credentials
    # into the ML services or the frontend.
    env = {key: value for key, value in os.environ.items() if key.upper() in ENV_NAMES}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1", PYTHONUTF8="1")
    return env


def paths():
    m01, m02, m03, m04, m05, m06 = [ML / name for name in SERVICE_NAMES]
    crop_dir = m01 / "artifacts/crop-recommendation"
    for file, expected in (
        (crop_dir / "model.joblib", "ca088012f1a7d7ca19c1c4d4066ca100e6d6004c8296aeef4f30b3b46184311e"),
        (m02 / "artifacts/final_model/fertilizer_recommendation_pipeline.joblib", "d4b13b0453a3949415948671cea4e7d888a4fb8b47d8311a39f120c7db542850"),
        (m06 / "artifacts/history-v1.json", "8bd030da3decf0b7e5736580e4ecd95f34da89d1238bee311e25e15e56255091"),
    ):
        if digest(file) != expected:
            raise RuntimeError("Pinned artifact mismatch: " + file.name)
    plans = [
        (8001, m01, PYTHON, "crop_recommendation.api.app:app", [],
         {"PYTHONPATH": str(m01 / "src"), "CROP_MODEL_ARTIFACT_DIR": str(crop_dir)}),
        (8002, m02, PYTHON, "app.main:app", [], {}),
        (8003, m03, m03 / ".venv/Scripts/python.exe", "service:app", [],
         {"PYTHONPATH": os.pathsep.join((str(m03 / "src"), str(ROOT / ".venv/Lib/site-packages")))}),
        (8004, m04, m04 / ".venv/Scripts/python.exe", "service:app", ["--app-dir", "src"], {}),
        (8005, ROOT, PYTHON, "service:app", ["--app-dir", str(m05 / "src")], {}),
        (8006, m06, m06 / ".venv/Scripts/python.exe", "api:app", ["--app-dir", "src"],
         {"M06_PRIVATE_RESEARCH": "true"}),
    ]
    for port, cwd, py, *_ in plans:
        if not cwd.is_dir() or not py.is_file():
            raise RuntimeError(f"Missing approved runtime for port {port}")
    return plans


def check_ports(ports):
    for port in ports:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                raise RuntimeError(f"Port {port} already occupied or unavailable; stop only your known old service") from None


def http_json(port, path):
    try:
        with OPENER.open(f"http://127.0.0.1:{port}{path}", timeout=3) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def wait_ready(proc, port, path, predicate, timeout=120):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if proc.poll() is not None:
            raise RuntimeError(f"Service on port {port} exited; review its private console output")
        try:
            status, data = http_json(port, path)
            if predicate(status, data):
                print(f"Verified port {port} {path}: HTTP {status}", flush=True)
                return data
        except (OSError, ValueError):
            pass
        time.sleep(1)
    raise RuntimeError(f"Readiness verification failed on port {port} {path}")


def child(command, cwd, env, processes):
    # No shell or reloader; only processes created by this runner are stopped.
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    proc = subprocess.Popen([str(item) for item in command], cwd=cwd, env=env, creationflags=flags)
    processes.append(proc)
    return proc


def start_ml(plans, processes):
    for port, cwd, py, entry, extra, overrides in plans:
        env = base_env()
        env.update(overrides)
        if port == 8006 and any(k in env for k in ("M06_FORECAST_SHA256", "M06_FINAL_COMPLETE_SHA256")):
            raise RuntimeError("M06 forecast promotion must remain disabled")
        proc = child([py, "-B", "-m", "uvicorn", entry, *extra, "--host", "127.0.0.1",
                      "--port", str(port), "--workers", "1", "--no-access-log"], cwd, env, processes)
        if port == 8002:
            wait_ready(proc, port, "/health", lambda code,d: code == 200 and d.get("status") == "healthy" and d.get("model_loaded") is True)
        elif port == 8006:
            wait_ready(proc, port, "/metadata", lambda code,d: code == 200 and d.get("history_available") is True and d.get("forecast_status") == "unavailable")
            code, data = http_json(port, "/health/ready")
            if code != 503 or data.get("status") != "unavailable":
                raise RuntimeError("M06 unexpectedly reports qualified predictive readiness")
            code, support = http_json(port, "/support")
            if code != 200 or len(support.get("series", [])) != 50 or any(support.get("forecast_support", {}).values()):
                raise RuntimeError("Unexpected M06 historical/support inventory")
            print("M06 private history: 50 supported series; forecast readiness HTTP 503 (expected)", flush=True)
        else:
            wait_ready(proc, port, "/health/ready", lambda code,d: code == 200 and d.get("status") == "ready")


def private_value(prompt, existing=None):
    value = getpass.getpass(prompt + (" [Enter to use configured value]: " if existing else ": "))
    value = value or existing
    if not value or not value.strip():
        raise RuntimeError("Required provider configuration missing")
    return value


def backend_env(u, values):
    if len(values.get("JWT_SECRET_KEY") or "") < 32:
        raise RuntimeError("Existing development JWT signing secret missing; do not rotate silently")
    if input("Type NONCOMMERCIAL-PRIVATE-LOCAL to approve private research artifacts and Open-Meteo free pilot: ") != "NONCOMMERCIAL-PRIVATE-LOCAL":
        raise RuntimeError("Local provider usage not approved")
    host = input("Approved SMTP STARTTLS host [smtp.gmail.com]: ").strip() or "smtp.gmail.com"
    port = int(input("SMTP STARTTLS port [587]: ").strip() or "587")
    if not 1 <= port <= 65535:
        raise RuntimeError("Invalid SMTP port")
    user = private_value("SMTP username", values.get("SMTP_USERNAME"))
    password = private_value("SMTP app password", values.get("SMTP_PASSWORD"))
    sender = private_value("Approved SMTP sender email", values.get("SMTP_FROM_EMAIL"))
    client = private_value("Google OAuth web client ID", values.get("GOOGLE_OAUTH_CLIENT_ID"))
    secret = private_value("Google OAuth client secret", values.get("GOOGLE_OAUTH_CLIENT_SECRET"))
    env = base_env()
    env.update(
        DATABASE_URL=u.render_as_string(hide_password=False), APP_ENV="development",
        JWT_SECRET_KEY=values["JWT_SECRET_KEY"], AUTH_COOKIE_SECURE="false",
        FRONTEND_BASE_URL=ORIGIN, CORS_ORIGINS=json.dumps([ORIGIN]), API_V1_PREFIX="/api/v1",
        UPLOAD_DIR=values.get("UPLOAD_DIR") or "uploads",
        EMAIL_PROVIDER="smtp", SMTP_HOST=host, SMTP_PORT=str(port), SMTP_USERNAME=user,
        SMTP_PASSWORD=password, SMTP_FROM_EMAIL=sender,
        GOOGLE_OAUTH_ENABLED="true", GOOGLE_OAUTH_CLIENT_ID=client, GOOGLE_OAUTH_CLIENT_SECRET=secret,
        GOOGLE_OAUTH_REDIRECT_URI=ORIGIN + "/api/v1/auth/google/callback",
        WEATHER_PROVIDER="open_meteo",
    )
    for index, name in enumerate(("CROP_RECOMMENDATION", "FERTILIZER_RECOMMENDATION", "DISEASE_DETECTION",
                                 "YIELD_PREDICTION", "IRRIGATION_ENGINE", "PRICE_FORECASTING"), start=8001):
        env[f"ML_{name}_URL"] = f"http://127.0.0.1:{index}"
    # Validate effective Pydantic settings without a provider request or DB mutation.
    code = """import os
from app.core.config import get_settings
from app.services.email_delivery import get_email_sender
s=get_settings()
if (s.DATABASE_URL != os.environ['DATABASE_URL'] or s.APP_ENV != 'development'
    or s.AUTH_COOKIE_SECURE or s.FRONTEND_BASE_URL != 'http://127.0.0.1:5173'
    or s.CORS_ORIGINS != ['http://127.0.0.1:5173'] or s.API_V1_PREFIX != '/api/v1'
    or s.EMAIL_PROVIDER != 'smtp' or not s.GOOGLE_OAUTH_ENABLED or s.WEATHER_PROVIDER != 'open_meteo'
    or s.GOOGLE_OAUTH_REDIRECT_URI != os.environ['GOOGLE_OAUTH_REDIRECT_URI']):
    raise RuntimeError('Configuration mismatch')
for k,v in os.environ.items():
    if k.startswith('ML_') and k.endswith('_URL') and getattr(s,k) != v: raise RuntimeError('ML URL mismatch')
get_email_sender()
"""
    subprocess.run([PYTHON, "-B", "-c", code], cwd=BACKEND, env=env, capture_output=True, check=True)
    print("Backend provider configuration validated without external provider requests.", flush=True)
    return env


def stop(processes):
    for proc in reversed(processes):
        if proc.poll() is not None:
            continue
        try:
            if os.name == "nt":
                proc.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                proc.terminate()
            proc.wait(timeout=8)
        except (OSError, subprocess.TimeoutExpired):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models-only", action="store_true", help="Check all six local service health contracts, then stop; no database/provider access")
    args = parser.parse_args()
    plans = paths()
    ports = list(range(8001, 8007))
    if not args.models_only:
        ports += [8000, 5173]
    check_ports(ports)
    processes = []
    try:
        if not args.models_only:
            u, values = configured_url()
            report = snapshot(u)
            require_reconciled(report)
            if report["revision"] != HEAD or report["knowledge"]["missing_keys"]:
                raise RuntimeError("Development database not prepared: approved migration and catalogue required")
            node = shutil.which("node.exe")
            vite = FRONTEND / "node_modules/vite/bin/vite.js"
            if not node or not vite.is_file():
                raise RuntimeError("Approved local frontend dependencies missing; do not auto-install")
            env = backend_env(u, values)
        start_ml(plans, processes)
        if args.models_only:
            print("All six ML service health contracts verified; no training or database access.", flush=True)
            return
        proc = child([PYTHON, "-B", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000",
                      "--workers", "1", "--no-access-log"], BACKEND, env, processes)
        wait_ready(proc, 8000, "/ready", lambda code,d: code == 200 and d.get("status") == "ready")
        wait_ready(proc, 8000, "/api/v1/auth/google/status", lambda code,d: code == 200 and d.get("enabled") is True)
        front_env = base_env()
        front_env["VITE_API_URL"] = ""
        front = child([node, vite, "--host", "127.0.0.1", "--port", "5173", "--strictPort"], FRONTEND, front_env, processes)
        wait_ready(front, 5173, "/api/v1/auth/google/status", lambda code,d: code == 200 and d.get("enabled") is True)
        print("Unified candidate ready at http://127.0.0.1:5173; M06 forecast unavailable by design.", flush=True)
        print("Use legitimate development accounts; Ctrl+C stops only this runner's app children. PostgreSQL remains running.", flush=True)
        while all(proc.poll() is None for proc in processes):
            time.sleep(2)
        raise RuntimeError("A managed service exited; stopping the remaining app children")
    finally:
        stop(processes)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Local application children stopped.")
    except Exception as exc:
        if isinstance(exc, RuntimeError):
            print("STOP:", str(exc), file=sys.stderr)
        else:
            print("STOP:", type(exc).__name__, "— examine private local environment, never share credentials", file=sys.stderr)
        raise SystemExit(1) from None
