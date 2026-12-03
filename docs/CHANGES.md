# What changed since the earlier zips (replace everything with this zip)

If you already uploaded or edited files, just **replace the whole project with this version**. Files that changed or are new:

| File | Status | What changed |
|---|---|---|
| `backend/main.py` | updated | Fixed WAV upload bug (source and output had the same filename); background transcription jobs |
| `backend/transcribe.py` | new | faster-whisper on CPU, reads WAV directly, timestamped lines |
| `backend/llm.py`, `prompts.py`, `chunking.py`, `audio.py` | unchanged logic | Gemini wrapper, prompts, fixed chunking, FFmpeg helpers |
| `frontend/app.py` | updated | Upload, progress bar, tabs, notes download |
| `requirements.txt` | updated | adds faster-whisper, numpy |
| `Dockerfile`, `start.sh`, `.dockerignore` | new | Docker deployment on Hugging Face |
| `notebooks/01_whisper_evaluation.ipynb` | updated | PDF alignment, CUDA 12 fix, GPU fallback |
| `notebooks/02_summary_quiz_evaluation.ipynb` | updated | Colab-only setup, reference summaries step |
| `notebooks/03_backend_test_and_deploy.ipynb` | new | Backend tests and Hugging Face deploy |
| `README.md` | rewritten | Matches the submission checklist; fill in the marked placeholders |
| `docs/` | new | architecture diagram, work plan, report outline |

After replacing the zip in Drive: use **Runtime > Restart session** in Colab before re-running notebooks.

## Latest fix: notebook 02 timeouts
| File | What changed |
|---|---|
| `backend/llm.py` | 90 s timeout per Gemini request; retries 429/503/timeouts using the delay Gemini asks for; wrong model names or bad keys fail immediately with a clear message |
| `backend/chunking.py` | default chunk size 250 -> 500 words (about half the API calls) |
| `notebooks/02_summary_quiz_evaluation.ipynb` | every Gemini answer cached in Drive so re-runs resume; topic chunking off by default (`RUN_TOPIC_CHUNKS`); progress dots |

## Latest: deployment moved to Streamlit Community Cloud
Hugging Face now requires a paid plan for Docker Spaces (notebook 03 deploy cell failed with 402 Payment Required).
| File | What changed |
|---|---|
| `frontend/app.py` | starts the FastAPI backend inside the app when none is running; reads hosted secrets; warms up Whisper in the background |
| `packages.txt` | new: installs FFmpeg on Streamlit Cloud |
| `.streamlit/secrets.toml.example` | new: which secrets to set |
| `scripts/check_repo.py` | new: checks required files, leaked keys, and README placeholders (`--final` fails if any remain) |
| `notebooks/03_...ipynb` | Test B now verifies the test file length; deploy section replaced with a pre-flight check and Streamlit steps; README export cell added to notebook 02 |
| `Dockerfile` | optional: authenticated, non-fatal model download |
| `README.md`, `docs/` | updated for Streamlit Cloud; section 6.4 filled with measured results |
