import hashlib
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from . import audio, llm, store, transcribe, youtube

app = FastAPI(title="Lecture AI")
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# In-memory job table (fine for one worker on a demo Space; resets on restart).
JOBS: dict[str, dict] = {}
UPLOAD_HASH: dict[str, str] = {}      # job_id -> sha256 of the uploaded file (cache key)


class TranscriptIn(BaseModel):
    transcript: str


@app.get("/health")
def health():
    return {"status": "ok", "whisper_model": transcribe.MODEL_NAME, "gemini_model": llm.MODEL}


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in audio.ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type '{ext}'. Use: {sorted(audio.ALLOWED_EXT)}")
    job_id = uuid.uuid4().hex[:8]
    src = UPLOAD_DIR / f"{job_id}{ext}"
    data = await file.read()
    UPLOAD_HASH[job_id] = hashlib.sha256(data).hexdigest()
    src.write_bytes(data)
    try:
        duration = audio.probe_duration(src)
    except Exception:
        src.unlink(missing_ok=True)
        raise HTTPException(400, "Could not read this file. It may be corrupted.")
    if duration > audio.MAX_SECONDS:
        src.unlink(missing_ok=True)
        raise HTTPException(400, f"File is {duration/60:.1f} min; the limit is {audio.MAX_SECONDS//60} min.")
    try:
        wav = audio.extract_audio(src, UPLOAD_DIR / f"{job_id}.wav")
    except Exception:
        raise HTTPException(400, "Could not extract audio from this file.")
    finally:
        src.unlink(missing_ok=True)          # keep only the small WAV, save disk space
    return {"job_id": job_id, "duration_sec": round(duration, 1)}


def _run_transcription(job_id: str, wav: Path, language: str, cache_key: str):
    try:
        def progress(p):
            JOBS[job_id]["progress"] = round(p, 3)
        lines, segs = transcribe.transcribe_file(wav, progress=progress, language=language)
        JOBS[job_id].update(status="done", progress=1.0, transcript="\n".join(lines), segments=segs)
        store.cache_put(cache_key, JOBS[job_id]["transcript"])
    except Exception as e:                    # report instead of hanging the UI
        JOBS[job_id].update(status="error", error=str(e))


@app.post("/transcribe/{job_id}")
def start_transcription(job_id: str, background: BackgroundTasks, language: str = "en"):
    wav = UPLOAD_DIR / f"{job_id}.wav"
    if not wav.exists():
        raise HTTPException(404, "Unknown job. Upload the file first.")
    if JOBS.get(job_id, {}).get("status") == "running":
        return {"job_id": job_id, "status": "running"}
    ck = store.key("stt", UPLOAD_HASH.get(job_id, job_id), language, transcribe.MODEL_NAME)
    hit = store.cache_get(ck)
    if hit:                                   # same file and language transcribed before: skip Whisper
        JOBS[job_id] = {"status": "done", "progress": 1.0, "transcript": hit, "error": None, "cached": True}
        return {"job_id": job_id, "status": "done"}
    JOBS[job_id] = {"status": "running", "progress": 0.0, "transcript": None, "error": None}
    background.add_task(_run_transcription, job_id, wav, language, ck)
    return {"job_id": job_id, "status": "running"}


@app.get("/jobs/{job_id}")
def job_status(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "Unknown job.")
    return JOBS[job_id]


def _cached(kind: str, fresh: bool, compute, *parts):
    """Return the stored result for identical input, or compute and store it. fresh=True forces a new result."""
    k = store.key(kind, *parts)
    if not fresh:
        hit = store.cache_get(k)
        if hit is not None:
            return hit
    out = compute()
    store.cache_put(k, out)
    return out


class LinkIn(BaseModel):
    url: str


@app.post("/youtube")
def from_youtube(body: LinkIn):
    try:
        url = youtube.normalise_url(body.url)
        return {"transcript": _cached("yt", False, lambda: youtube.transcript(url), url)}
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(502, f"{e} Check that the video is public.")


@app.post("/summary")
def summary(body: TranscriptIn, mode: str = "chunked", lang: str = "English", fresh: bool = False):
    fn = llm.summarise_chunked if mode == "chunked" else llm.summarise_single_pass
    return {"summary": _cached("summary", fresh, lambda: fn(body.transcript, lang), body.transcript, mode, lang)}


@app.post("/concepts")
def concepts(body: TranscriptIn, lang: str = "English", fresh: bool = False):
    return {"concepts": _cached("concepts", fresh, lambda: llm.extract_concepts(body.transcript, lang), body.transcript, lang)}


@app.post("/quiz")
def quiz(body: TranscriptIn, n: int = 8, lang: str = "English", fresh: bool = False):
    return {"questions": _cached("quiz", fresh, lambda: llm.generate_quiz(body.transcript, n, lang), body.transcript, n, lang)}


# ---------- lecture history (per user code) ----------
class HistoryIn(BaseModel):
    owner: str
    id: str | None = None
    title: str
    data: dict


def _owner_checked(fn, *a):
    try:
        return fn(*a)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/history")
def history_list(owner: str):
    return {"items": _owner_checked(store.history_list, owner)}


@app.get("/history/{hid}")
def history_get(hid: str, owner: str):
    row = _owner_checked(store.history_get, owner, hid)
    if not row:
        raise HTTPException(404, "Lecture not found.")
    return row


@app.post("/history")
def history_save(body: HistoryIn):
    return {"id": _owner_checked(store.history_save, body.owner, body.id, body.title[:120], body.data)}


@app.delete("/history/{hid}")
def history_delete(hid: str, owner: str):
    _owner_checked(store.history_delete, owner, hid)
    return {"ok": True}


class RenameIn(BaseModel):
    owner: str
    title: str


@app.patch("/history/{hid}")
def history_rename(hid: str, body: RenameIn):
    _owner_checked(store.history_rename, body.owner, hid, body.title)
    return {"ok": True}
