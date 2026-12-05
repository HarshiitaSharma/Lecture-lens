"""Plumbing between the Streamlit UI and the FastAPI backend.   OWNER: Harshita

- secrets -> environment variables (must run before `backend` is imported)
- starts the embedded backend when the host only runs `streamlit run`
- post() / transcribe_upload() helpers
- session-state defaults and reset
"""
import os
import socket
import sys
import threading
import time
from pathlib import Path

import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # so `backend` can be imported on any host

# Hosted secrets (Streamlit Cloud) -> environment variables, BEFORE the backend is imported.
try:
    for _k in ("GEMINI_API_KEY", "GEMINI_MODEL", "WHISPER_MODEL", "WHISPER_LANGUAGE", "HF_TOKEN"):
        if _k in st.secrets and _k not in os.environ:
            os.environ[_k] = str(st.secrets[_k])
except Exception:
    pass   # no secrets file (local runs use .env)


def _port_open(host, port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


@st.cache_resource
def start_embedded_backend():
    """Hosts like Streamlit Cloud only run `streamlit run`, so start the FastAPI backend inside this process.
    If a backend is already listening (local dev, Docker), use that one instead."""
    host, port = "127.0.0.1", int(os.getenv("BACKEND_PORT", "8000"))
    if _port_open(host, port):
        return f"http://{host}:{port}"
    import uvicorn
    from backend.main import app as api
    server = uvicorn.Server(uvicorn.Config(api, host=host, port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(100):
        if _port_open(host, port):
            break
        time.sleep(0.1)

    def warm_up():   # download/load Whisper in the background so the first upload is not slow
        try:
            from backend import transcribe
            transcribe.get_model()
        except Exception as e:
            print("Whisper warm-up skipped:", e)
    threading.Thread(target=warm_up, daemon=True).start()
    return f"http://{host}:{port}"


def backend_url() -> str:
    return os.getenv("BACKEND_URL") or start_embedded_backend()


def post(path, **kw):
    r = requests.post(f"{backend_url()}{path}", timeout=kw.pop("timeout", 300), **kw)
    if not r.ok:
        try:
            msg = r.json().get("detail", r.text)
        except Exception:
            msg = r.text
        raise RuntimeError(msg)
    return r.json()


def transcribe_upload(up):
    """Upload a file, run Whisper on the backend and poll until done. Returns the transcript text."""
    base = backend_url()
    info = post("/upload", files={"file": (up.name, up.getvalue())})
    post(f"/transcribe/{info['job_id']}")
    bar = st.progress(0.0, text="Transcribing...")
    start = time.time()
    while time.time() - start < 20 * 60:
        job = requests.get(f"{base}/jobs/{info['job_id']}", timeout=30).json()
        if job["status"] == "done":
            bar.progress(1.0, text="Done")
            return job["transcript"]
        if job["status"] == "error":
            raise RuntimeError(job["error"])
        bar.progress(float(job.get("progress", 0)), text=f"Transcribing... {int(job.get('progress', 0) * 100)}%")
        time.sleep(2)
    raise RuntimeError("Transcription timed out.")


# ---------- session state shared by all views ----------
def init_state(ss) -> None:
    for k in ("transcript", "summary", "concepts", "quiz"):
        ss.setdefault(k, None)
    ss.setdefault("quiz_ver", 0)          # bumped to reset the quiz answers
    ss.setdefault("quiz_checked", False)  # True after "Check answers"


def reset_results(ss) -> None:
    """Forget generated material (call when a new transcript is loaded)."""
    ss.summary = ss.concepts = ss.quiz = None
    ss.quiz_ver += 1
    ss.quiz_checked = False
