# Lecture Lens – AI-Powered Lecture Summarisation Platform

**Turn lecture recordings into structured study material with AI.**

Lecture Lens is an AI-powered learning assistant that transforms lecture recordings into structured, easy-to-understand learning resources. It combines automatic speech recognition and generative AI to help students convert lengthy lectures into transcripts, summaries, key concepts and interactive practice quizzes.

Instead of manually revisiting hours of recorded lectures, students can generate and review their study material through a single platform.

## Features

- **Lecture Upload:** Upload lecture recordings in MP4, MKV, WEBM, MP3, WAV and M4A formats (up to 60 minutes).
- **YouTube Transcription:** Generate timestamped transcripts directly from public YouTube lecture videos.
- **Multilingual Speech Recognition:** Transcribe lectures in English, Hindi, Punjabi, Urdu, Bengali, Tamil and other supported languages.
- **AI-Powered Summarisation:** Generate structured lecture summaries using Google Gemini.
- **Key Concept Extraction:** Identify important concepts, definitions and their corresponding timestamps.
- **Automatic Quiz Generation:** Generate multiple-choice questions with four options, difficulty levels, correct answers and explanations.
- **Interactive Quiz:** Attempt questions, check answers, view explanations and track your score.
- **Study Material Export:** Download generated notes in Word (.docx), PDF and Markdown formats.
- **Lecture History:** Save, revisit and manage previously generated lecture materials.

## How It Works

Lecture Lens follows a modular processing pipeline combining speech recognition, natural language processing and generative AI.

1. **Input:** Upload a lecture recording, provide a public YouTube link or paste an existing transcript.
2. **Audio Processing:** FFmpeg extracts audio and converts it into 16 kHz mono WAV format.
3. **Speech Recognition:** Faster-Whisper generates timestamped transcripts from uploaded recordings.
4. **Transcript Processing:** The transcript is validated and processed for downstream AI tasks.
5. **AI Processing:** Google Gemini generates summaries, extracts key concepts and creates practice questions.
6. **Learning Interface:** The Streamlit frontend presents the generated resources through separate interactive sections.
7. **Export:** Students can download their study material for offline revision.

### Architecture

```mermaid
flowchart TD
    A[Lecture Input] --> B{Input Type}
    B --> C[Video / Audio Upload]
    B --> D[YouTube Link]
    B --> E[Paste Transcript]

    C --> F[FFmpeg Audio Extraction]
    F --> G[Faster-Whisper]
    D --> H[Gemini Video Transcription]
    E --> I[Transcript]
    G --> I
    H --> I

    I --> J[Transcript Processing]
    J --> K[Google Gemini]

    K --> L[Lecture Summary]
    K --> M[Key Concepts]
    K --> N[Quiz Generation]

    L --> O[Streamlit Dashboard]
    M --> O
    N --> O

    O --> P[Interactive Learning]
    O --> Q[DOCX / PDF / Markdown Export]
```

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend | FastAPI |
| Speech Recognition | Faster-Whisper |
| Generative AI | Google Gemini API |
| Audio Processing | FFmpeg |
| Data Validation | Pydantic |
| API Communication | REST API |
| Data Storage | SQLite |
| Document Export | python-docx, FPDF2 |
| Numerical Processing | NumPy |
| Deployment | Streamlit Community Cloud |

## Project Structure

```text
Lecture-lens/
│
├── backend/
│   ├── main.py
│   ├── audio.py
│   ├── transcribe.py
│   ├── youtube.py
│   ├── llm.py
│   ├── prompts.py
│   ├── chunking.py
│   ├── store.py
│   └── export.py
│
├── frontend/
│   ├── app.py
│   ├── api.py
│   ├── theme.py
│   ├── views_input.py
│   ├── views_study.py
│   └── views_history.py
│
├── data/
│   └── sample_transcript.txt
│
├── docs/
│   ├── architecture.png
│   ├── CHANGES.md
│   ├── REPORT_OUTLINE.md
│   └── WORK_PLAN.md
│
├── notebooks/
│   ├── 01_whisper_evaluation.ipynb
│   ├── 02_summary_quiz_evaluation.ipynb
│   └── 03_backend_test_and_deploy.ipynb
│
├── scripts/
│   ├── check_repo.py
│   └── test_llm.py
│
├── .streamlit/
├── requirements.txt
├── packages.txt
├── Dockerfile
├── start.sh
├── .env.example
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10+
- FFmpeg
- Git
- Google Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/HarshiitaSharma/Lecture-lens.git
cd Lecture-lens
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows**
```bash
.venv\Scripts\activate
```

**Linux / macOS**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install FFmpeg

Install FFmpeg and ensure it is accessible through your system PATH.

Verify installation:

```bash
ffmpeg -version
```

### 5. Configure environment variables

Create a `.env` file in the project root using `.env.example`.

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
BACKEND_URL=http://localhost:8000
```

Use a Gemini model currently supported by your API key. Never commit your actual API key to GitHub.

### 6. Run the application

Start the Streamlit application:

```bash
streamlit run frontend/app.py
```

The application automatically starts the FastAPI backend if one is not already running.

Open:

```text
http://localhost:8501
```

### Optional: Run the backend separately

For independent backend development, open another terminal:

```bash
uvicorn backend.main:app --reload
```

API documentation:

```text
http://localhost:8000/docs
```

## API Endpoints

The FastAPI backend provides the following endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check backend status |
| POST | `/upload` | Upload and validate lecture media |
| POST | `/transcribe/{job_id}` | Start background transcription |
| GET | `/jobs/{job_id}` | Check transcription progress |
| POST | `/youtube` | Generate a YouTube transcript |
| POST | `/summary` | Generate lecture summaries |
| POST | `/concepts` | Extract key concepts |
| POST | `/quiz` | Generate practice questions |
| GET | `/history` | Retrieve saved lectures |
| POST | `/history` | Save lecture material |
| GET | `/history/{hid}` | Retrieve a saved lecture |
| DELETE | `/history/{hid}` | Delete a saved lecture |

Interactive API documentation is available at `/docs`.

## AI Processing Methodology

**1. Speech Recognition**

Faster-Whisper converts uploaded lecture recordings into timestamped text. Audio is processed using VAD filtering and configurable Whisper models.

For YouTube videos, Gemini processes the public video directly and generates timestamped transcripts without downloading the video.

**2. Transcript Chunking**

Long transcripts are divided into manageable sections using fixed-size chunking to support processing within model context limits.

**3. Lecture Summarisation**

Two approaches are supported:

- Single-pass summarisation for shorter transcripts.
- Chunk-based map-reduce summarisation for longer transcripts.

The automatic mode selects the approach based on transcript length.

**4. Key Concept Extraction**

Gemini identifies important concepts and generates concise definitions with corresponding timestamps.

**5. Quiz Generation**

Structured MCQs are generated using Pydantic response schemas. Each question includes four options, one correct answer, an explanation and a difficulty label.

## Evaluation

The project includes dedicated evaluation notebooks:

| Notebook | Focus |
|---|---|
| `01_whisper_evaluation.ipynb` | Speech recognition evaluation |
| `02_summary_quiz_evaluation.ipynb` | Summary and quiz evaluation |
| `03_backend_test_and_deploy.ipynb` | Backend testing and deployment |

Evaluation focuses on:

- Word Error Rate (WER) for transcription.
- ROUGE and BERTScore for summarisation.
- Relevance and accuracy of extracted concepts.
- Quiz answer correctness and transcript grounding.
- Functional testing of the application.

## Deployment

The application is configured for deployment on **Streamlit Community Cloud**.

Deployment steps:

1. Push the project repository to GitHub.
2. Connect the repository to Streamlit Community Cloud.
3. Set `frontend/app.py` as the application entry point.
4. Add the required Gemini API credentials under App Settings → Secrets.
5. Deploy the application.

Example Streamlit secrets:

```toml
GEMINI_API_KEY = "your_gemini_api_key"
GEMINI_MODEL = "gemini-2.5-flash"
WHISPER_MODEL = "base"
```

FFmpeg is installed through `packages.txt`.

## Future Scope

- Improved topic-based transcript segmentation.
- More advanced lecture understanding and context retention.
- Customisable quiz difficulty and question types.
- Flashcard generation and spaced-repetition learning.
- Improved multilingual transcription and summarisation.
- More comprehensive evaluation of generated learning resources.

## Contributors

- **Harshita Sharma**
- **Diksha**

Developed as part of the Neural Networks and Deep Learning Lab – Mini AI Product Development Project.

---

**Lecture Lens – Making lecture revision smarter, structured and more accessible.**
