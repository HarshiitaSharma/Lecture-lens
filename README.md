# Lecture Lens - AI Lecture Video Summarisation Platform

**Turn lecture recordings into a timestamped transcript, structured notes, key concepts and a practice quiz.**

| | |
|---|---|
| **Live app** | [<LIVE_APP_URL>](https://lecture-lens-amkgcwchrpbi6espxfpehc.streamlit.app/) |
| **Demo video** | [Watch Demo]

https://github.com/user-attachments/assets/a3fff7de-0b18-48b0-a993-86701754361b

 |
| **GitHub** | https://github.com/HarshiitaSharma/Lecture-lens |
| **Course** | Neural Networks and Deep Learning Lab - Mini AI Product Development Project (Project 32, Category D: Multimodal and Generative AI) |
| **Team** | Harshita Sharma (MCO23378), Diksha Garg (MCO23376) |

---

## 1. Problem and target users

Recorded lectures are long, and the important ideas are buried in hours of speech. Students make notes and practice questions by hand, which takes a lot of time.

**Target users:** university students revising from recorded lectures (including lectures in Indian languages, with notes written in the language they choose).

**What the system produces from one lecture:**

- A full timestamped transcript
- A structured summary with section headings and key takeaways
- 6-10 key concepts with definitions and timestamps
- A multiple-choice quiz (4 options, explanation, difficulty and timestamp per question)
- Notes in the language of the user's choice, even when the lecture is in another language
- Downloadable notes (Word, PDF, Markdown) and a saved lecture history

Every generated output is grounded in the lecture: the prompts instruct the model to use only what the speaker said.

## 2. Features

- **Upload** MP4, MKV, WEBM, MP3, WAV or M4A files (up to 60 minutes), or **paste a public YouTube link**, or paste an existing transcript.
- **Speech recognition** with Faster-Whisper, running on CPU (int8), so no GPU is needed.
- **YouTube transcription** with Gemini reading the public video directly (nothing is downloaded).
- **AI study material** with Google Gemini: summary, key concepts, quiz.
- **Result caching:** repeat requests for identical input are answered instantly from SQLite. "Regenerate" forces a fresh result.
- **Lecture history** saved per personal code, with open, rename and delete.
- **Export** to Word (.docx), PDF and Markdown.
- **Input validation and clear error messages** (file type, corrupt file, duration limit, too-short transcript, invalid YouTube link, Gemini failures).

## 3. System architecture

![Architecture](docs/architecture.png)

```mermaid
flowchart TD
    A[Lecture Input] --> B{Input Type}
    B --> C[Video / Audio Upload]
    B --> D[YouTube Link]
    B --> E[Paste Transcript]

    C --> F[FFmpeg: 16 kHz mono WAV]
    F --> G[Faster-Whisper]
    D --> H[Gemini video transcription]
    E --> I[Timestamped transcript]
    G --> I
    H --> I

    I --> J[Validation and chunking]
    J --> K[Google Gemini]

    K --> L[Summary]
    K --> M[Key concepts]
    K --> N[Quiz]

    L --> O[Streamlit dashboard]
    M --> O
    N --> O

    O --> P[Interactive learning]
    O --> Q[DOCX / PDF / Markdown export]
```

**Components**

| Layer | Technology | Role |
|---|---|---|
| Frontend | Streamlit | Upload, progress, tabs for transcript / summary / concepts / quiz, downloads, history sidebar |
| Backend / API | FastAPI | Validation, background transcription jobs, AI calls, caching, history |
| Speech recognition | Faster-Whisper (`base` by default) | Audio to timestamped text |
| Generative AI | Google Gemini API | Summaries, concepts, quiz, YouTube transcription |
| Audio processing | FFmpeg / ffprobe | Duration check and conversion to 16 kHz mono WAV |
| Data layer | SQLite | Result cache and per-user lecture history |
| Validation | Pydantic | Request bodies and structured Gemini output (`ConceptList`, `Quiz`) |
| Export | python-docx, fpdf2 | Notes as Word and PDF |

### Workflow (uploaded file)

1. The Streamlit UI sends the file to `POST /upload`. The backend checks the extension, measures the duration with `ffprobe` (rejects files over 60 minutes) and converts the audio to 16 kHz mono WAV with FFmpeg. It returns a `job_id`.
2. `POST /transcribe/{job_id}` checks the cache (key = SHA-256 of the file + language + Whisper model). On a miss it starts a background task.
3. Faster-Whisper transcribes the audio (VAD filter, beam size 5). Segments are merged into about 30-second `[HH:MM:SS] text` lines.
4. The UI polls `GET /jobs/{job_id}` to show a progress bar, then stores the transcript in the session and in the history database.
5. "Generate study material" calls `/summary`, `/concepts` and `/quiz`. Each call goes through the cache, then `llm.py`, then Gemini.
6. Results are shown in tabs and can be exported.

For YouTube links, step 1 to 3 are replaced by `POST /youtube`, where Gemini transcribes the video directly.

## 4. AI components and design decisions

**Speech recognition: Whisper (via Faster-Whisper).** A pretrained transformer encoder-decoder for speech. We use the CTranslate2-based `faster-whisper` with int8 quantisation so it runs on a free CPU host. We compared model sizes (Section 7) and chose `base` as the cheapest model with acceptable accuracy and a CPU real-time factor well below 1.

**Language model: Gemini (prompted, zero-shot).** Prompts are in `backend/prompts.py`. Key design choices:

- **Grounding by prompt:** each prompt tells the model to use only the transcript and not add outside facts.
- **Structured output:** concepts and quiz use a JSON response schema (Pydantic). Output is parsed defensively and retried once on malformed JSON.
- **Quiz validation:** after generation, questions without exactly four distinct non-empty options or with an invalid answer index are dropped.
- **Summarisation strategy:** transcripts up to 4,500 words use a single pass. Longer transcripts use **map-reduce**: the transcript is split into chunks of about 500 words, each chunk is summarised (3 in parallel), then the partial summaries are combined.
- **Robustness:** retry with back-off on rate limits and server errors, per-request timeout, and automatic fallback to other Gemini models if one is unavailable.
- **Temperature 0.3** for consistent, less creative output.

**Why not RAG or fine-tuning?** A lecture transcript of up to an hour fits in the model's context window, and the task needs coverage of the whole lecture (summary, concepts, quiz), not retrieval of a few passages. We therefore use prompting with map-reduce for long inputs instead. Retrieval over the transcript would be a natural extension for a "chat with the lecture" feature (see Future work).

**Why this is more than an API wrapper:** the system includes an ASR pipeline with audio preprocessing, background job handling, chunking and map-reduce, schema-validated generation, output validation, caching, and a documented evaluation of its components.

## 5. Installation and setup

**Prerequisites:** Python 3.11, FFmpeg, Git, a Google Gemini API key.

```bash
git clone https://github.com/HarshiitaSharma/Lecture-lens.git
cd Lecture-lens
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ffmpeg -version                    # must work; install FFmpeg first if not
```

Create a `.env` file from `.env.example`:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Use a model name that your API key can access (see Google AI Studio). If the configured model is unavailable, the app tries the models in `GEMINI_FALLBACK_MODELS` automatically. Never commit your real key.

Run the app:

```bash
streamlit run frontend/app.py
```

Open http://localhost:8501. The app starts the FastAPI backend automatically if none is running.

To run the backend on its own (for example to test endpoints):

```bash
uvicorn backend.main:app --reload
```

Interactive API docs: http://localhost:8000/docs

### Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | none (required) | Gemini access |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Primary Gemini model |
| `GEMINI_FALLBACK_MODELS` | `gemini-3.5-flash-lite,gemini-3.5-flash,gemini-3.1-flash-lite` | Tried in order if the primary is unavailable |
| `GEMINI_TIMEOUT_MS` / `GEMINI_RETRIES` | `120000` / `4` | Per-request timeout and retry count |
| `GEMINI_MAX_OUTPUT_TOKENS` | `16384` | Output limit per call |
| `SINGLE_PASS_MAX_WORDS` | `4500` | Above this length, summaries use map-reduce |
| `WHISPER_MODEL` | `base` | `tiny`, `base` or `small` |
| `WHISPER_DEVICE` / `WHISPER_COMPUTE` | `cpu` / `int8` | Whisper runtime |
| `WHISPER_LANGUAGE` | `en` | Default language (`auto` to detect) |
| `LL_DATA_DIR` | `data` | Folder for the SQLite database |
| `BACKEND_URL` / `BACKEND_PORT` | auto / `8000` | Use an already running backend |

## 6. API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend status, Whisper and Gemini model names |
| POST | `/upload` | Validate and convert lecture media, returns `job_id` |
| POST | `/transcribe/{job_id}` | Start (or reuse cached) transcription |
| GET | `/jobs/{job_id}` | Job status and progress |
| POST | `/youtube` | Timestamped transcript from a public YouTube link |
| POST | `/summary` | Summary (`mode=chunked` or single-pass, `lang`, `fresh`) |
| POST | `/concepts` | Key concepts (`lang`, `fresh`) |
| POST | `/quiz` | Quiz (`n` questions, `lang`, `fresh`) |
| GET | `/history` | List saved lectures for a personal code |
| GET | `/history/{id}` | Open a saved lecture |
| POST | `/history` | Save or update a lecture |
| PATCH | `/history/{id}` | Rename a lecture |
| DELETE | `/history/{id}` | Delete a lecture |

## 7. Evaluation

Evaluation code and raw outputs are in `notebooks/`. All results below are copied from the notebook outputs.

**Data:** three MIT OpenCourseWare algorithms lectures with their official transcripts. Notebook 01 uses short clips from each; notebook 02 uses a 15-minute excerpt of each lecture. All evaluation is on **English** lectures.

### 7.1 Speech recognition (notebook 01)

Six 3-minute clips (3 lectures x 2 clips, 18 minutes of audio). The reference is the official PDF transcript, located for each clip by ends-free edit-distance alignment, and every model is scored against the same fixed text. Lower WER is better. RTF (real-time factor) is processing time divided by audio length.

| Device | Model | WER | RTF |
|---|---|---|---|
| CPU (int8) | tiny | 0.080 | 0.068 |
| CPU (int8) | **base** | **0.054** | **0.146** |
| GPU | tiny | 0.079 | 0.017 |
| GPU | base | 0.051 | 0.021 |
| GPU | small | 0.042 | 0.030 |

**Decision:** `base` on CPU, because the deployed app runs on CPU and `base` is clearly more accurate than `tiny` while staying far faster than real time. `small` is more accurate but was only tested on GPU.

### 7.2 Summarisation: two configurations (notebook 02)

Three lectures, compared with ROUGE and BERTScore against reference summaries written by the team, and with a **blind** human rubric (configuration names hidden, scores 1-5).

| Configuration | ROUGE-1 | ROUGE-L | BERTScore F1 | Coverage | Accuracy | Conciseness |
|---|---|---|---|---|---|---|
| Fixed chunks (map-reduce, about 5 chunks) | 0.433 | 0.211 | 0.814 | 4.67 | 4.00 | 3.00 |
| Single pass | 0.422 | 0.199 | 0.791 | 4.67 | **4.67** | **4.33** |

**Finding:** the automatic metrics slightly favour chunked summaries, but the blind human rubric favours single pass for accuracy and conciseness. Automatic metrics against one reference summary are weak for this task. We therefore use single pass for transcripts up to 4,500 words and map-reduce only for longer ones, where the transcript may not fit in one call. With only three lectures, these results are indicative, not conclusive.

### 7.3 Quiz generation (notebook 02)

9 runs (3 lectures x 3 runs), 72 questions in total.

| Measure | Result |
|---|---|
| JSON validity | 1.00 (9 of 9 runs) |
| Structural validity (4 distinct options, valid answer index) | 1.00 (72 of 72 questions) |
| Grounding score (cosine similarity between question and transcript) | mean 0.599, min 0.338, max 0.787 |
| Questions above the grounding threshold (0.532) | 54 of 72 |
| Manual check of 30 questions: answerable from the lecture | 100% |
| Manual check of 30 questions: exactly one correct option | 93% |

The grounding score is an **offline evaluation measure**. The live app currently checks quiz structure only; it does not filter by grounding.

### 7.4 Backend tests (notebook 03, run on Colab CPU)

| Test | Result |
|---|---|
| Transcription module on a 3-minute clip | 180 s of audio in 28 s (RTF 0.16, includes one-time model load) |
| Full API flow (`/upload`, `/transcribe`, `/jobs`) on a 10-minute file | Completed in about 91 s |
| Error handling: wrong file type, corrupt file, unknown job, over-length file | Each returned a clear message (HTTP 400 / 404) |

The longest end-to-end test was 10 minutes. The 60-minute limit has not been tested end to end on the deployed app, and processing time on a free shared CPU is expected to be several minutes for a long lecture.

## 8. Data, models, licences and privacy

| Item | Source | Licence / terms |
|---|---|---|
| Evaluation lectures and transcripts | MIT OpenCourseWare | CC BY-NC-SA 4.0 (used for non-commercial evaluation only; not redistributed in this repo) |
| Whisper models | OpenAI Whisper, via `faster-whisper` | MIT |
| Gemini API | Google | Google Gemini API terms |
| Libraries | FastAPI, Streamlit, Pydantic, python-docx, fpdf2, NumPy | Open-source licences as published by each project |

**Privacy notes**

- Uploaded media is converted to WAV on the server. The extracted WAV file is not deleted automatically and remains until the host restarts.
- Transcripts are sent to the Gemini API to generate study material. Do not upload confidential or private recordings.
- Lecture history is stored in SQLite under a **personal code** (hashed). This is a convenience feature, not real authentication.
- API keys are read from environment variables or platform secrets and are never stored in the repository.

## 9. Deployment

The app is deployed on **Streamlit Community Cloud** (free): https://lecture-lens-amkgcwchrpbi6espxfpehc.streamlit.app/

1. Push the repository to GitHub.
2. In Streamlit Community Cloud, create an app from the repo and set `frontend/app.py` as the entry point.
3. Under App settings > Secrets, add:

```toml
GEMINI_API_KEY = "your_key_here"
GEMINI_MODEL = "gemini-3.5-flash-lite"
WHISPER_MODEL = "base"
```

4. FFmpeg is installed from `packages.txt`.

Streamlit Cloud only runs `streamlit run`, so `frontend/api.py` starts the FastAPI backend inside the same process (embedded backend) and loads the Whisper model in the background. If a backend is already running (local development, Docker), the app uses that one instead. A `Dockerfile` and `start.sh` are included as an optional container setup (FastAPI on port 8000, Streamlit on port 7860).

## 10. Limitations

- **Hallucination:** prompts restrict the model to the transcript, but Gemini can still add or distort details. Quiz questions are structurally validated, not fact-checked: in our manual check, about 7% of questions did not have exactly one clearly correct answer.
- **Transcription quality:** Whisper `base` can mis-hear technical terms, accents and non-English speech. Multilingual transcription is supported but was **not evaluated**; Whisper `small` is recommended for Hindi, Punjabi and other languages.
- **YouTube transcripts** come from Gemini, not Whisper. Timestamps are approximate and the output is not deterministic.
- **Small evaluation:** three English lectures and one reference summary each, so results are indicative only.
- **Scale and persistence:** the job table is in memory (lost on restart), one transcription runs at a time, and on free hosting the SQLite file may be lost on redeploy.
- **Free-tier limits:** Gemini rate limits and shared CPU can slow generation.
- **PDF export** supports Latin-script text only; use the Word file for other scripts.
- **Not authentication:** the personal code does not protect history from someone who knows the code.

## 11. Future work

- Topic-based transcript segmentation instead of fixed-size chunks.
- A "chat with the lecture" feature using embeddings and retrieval, with timestamp citations.
- Grounding-based filtering of quiz questions in the live app.
- Flashcards and spaced repetition.
- Evaluation on Hindi and Punjabi lectures and with Whisper `small`.
- A larger evaluation with more lectures and more reference summaries.

## 12. Project structure

```text
Lecture-lens/
├── backend/
│   ├── main.py          FastAPI routes, job table, cache helper
│   ├── audio.py         file validation, ffprobe, FFmpeg conversion
│   ├── transcribe.py    Faster-Whisper transcription and timestamping
│   ├── youtube.py       YouTube link to transcript via Gemini
│   ├── llm.py           Gemini wrapper: retries, fallback, summaries, concepts, quiz
│   ├── prompts.py       prompt templates
│   ├── chunking.py      fixed-size transcript chunking
│   ├── store.py         SQLite cache and lecture history
│   └── export.py        Word and PDF export
├── frontend/
│   ├── app.py           Streamlit entry point
│   ├── api.py           backend start-up, HTTP helpers, session state
│   ├── views_input.py   upload, YouTube link, paste, transcript tab
│   ├── views_study.py   generate button, summary, concepts, quiz, downloads
│   ├── views_history.py history sidebar
│   └── theme.py         styling and HTML helpers
├── notebooks/           evaluation notebooks (01 Whisper, 02 summary and quiz, 03 backend tests)
├── data/                sample transcript
├── docs/                architecture diagram
├── scripts/             helper scripts (check_repo.py: pre-submission secret and README check)
├── requirements.txt, packages.txt, .env.example
└── Dockerfile, start.sh (optional container setup)
```

## 13. Team contributions

| Member | Main contributions |
|---|---|
| **Harshita Sharma (MCO23378)** | Audio and transcription pipeline (FFmpeg, Faster-Whisper), FastAPI backend, Streamlit plumbing and input views, Whisper evaluation, backend tests, deployment |
| **Diksha Garg (MCO23376)** | Gemini generation (summary, concepts, quiz), prompts, Streamlit study views and theme, summary, quiz evaluation and frontend|

Both team members reviewed and can explain the complete project, not only their own modules.

## 14. AI assistance disclosure

We used an AI assistant (Claude, by Anthropic) to help plan the project, scaffold and debug code. We reviewed, tested and can explain all submitted code. The reference summaries, blind rubric scores and manual quiz checks used in the evaluation were produced by the team, and all reported numbers are copied from the notebook outputs.

---

*Lecture Lens - making lecture revision smarter, structured and more accessible.*
