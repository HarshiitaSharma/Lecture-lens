"""Gemini wrapper: summaries, concepts, quiz. Model name comes from GEMINI_MODEL.

Hardened for hosted use:
- structured output is parsed defensively (falls back to parsing the raw text, retries once)
- quiz questions are validated after generation and bad ones are dropped
- chunk summaries run in parallel (3 at a time) so long lectures do not time out
- summarise() picks single-pass for short transcripts (better in our own evaluation) and chunked for long ones
"""
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from . import prompts
from .chunking import fixed_chunks

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# If the configured model is retired / unavailable (404), these are tried in order automatically.
FALLBACK_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-3.5-flash,gemini-3.1-flash-lite").split(",") if m.strip()]
TIMEOUT_MS = int(os.getenv("GEMINI_TIMEOUT_MS", "120000"))        # per request, so a call can never hang forever
RETRIES = int(os.getenv("GEMINI_RETRIES", "4"))
MAX_OUT = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "16384"))      # generous: thinking models count thinking tokens here
SINGLE_PASS_MAX_WORDS = int(os.getenv("SINGLE_PASS_MAX_WORDS", "4500"))
MIN_WORDS = 30
# Errors worth retrying: rate limits, server overload, timeouts. Anything else (bad key, wrong model name) fails at once.
RETRIABLE = ("429", "RESOURCE_EXHAUSTED", "500", "502", "503", "504", "UNAVAILABLE",
             "DEADLINE", "TIMEOUT", "TIMED OUT", "OVERLOADED", "CONNECTION")
_client = None
_client_lock = threading.Lock()


class Concept(BaseModel):
    term: str
    definition: str
    timestamp: str


class ConceptList(BaseModel):
    concepts: list[Concept]


class MCQ(BaseModel):
    question: str
    options: list[str] = Field(min_length=4, max_length=4)
    answer_index: int = Field(ge=0, le=3)
    difficulty: str
    explanation: str
    timestamp: str


class Quiz(BaseModel):
    questions: list[MCQ]


def _get_client():
    global _client
    with _client_lock:
        if _client is None:
            key = os.environ.get("GEMINI_API_KEY")
            if not key:
                raise RuntimeError("GEMINI_API_KEY is not set. Add it to the app's secrets (Settings > Secrets).")
            _client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))
        return _client


def _model_hint() -> str:
    """When the model name is wrong or retired, say which models this key can use."""
    try:
        names = [m.name.replace("models/", "") for m in _get_client().models.list()
                 if "generateContent" in (getattr(m, "supported_actions", None) or ["generateContent"])]
        flash = [n for n in names if "flash" in n][:8]
        return f"  >> Set GEMINI_MODEL to one of: {', '.join(flash or names[:8])}"
    except Exception:
        return "  >> Set GEMINI_MODEL to a current model name (see Google AI Studio)."


def _retry_delay(msg: str, attempt: int) -> float:
    """Use the wait time Gemini asks for on a 429 ('retry in 23s'); otherwise back off exponentially."""
    m = re.search(r"retry in ([0-9.]+)\s*s", msg, re.I) or re.search(r"retryDelay['\"]?\s*:\s*['\"]?([0-9.]+)s", msg)
    if m:
        return min(float(m.group(1)) + 2, 45)
    return min(4 * 2 ** attempt, 30)


def _is_model_missing(msg: str) -> bool:
    u = msg.upper()
    return "404" in u or "NOT_FOUND" in u or "NO LONGER AVAILABLE" in u


def _generate(prompt: str, schema=None, retries: int | None = None, **extra):
    """Call Gemini. Retries transient errors (429/5xx) with back-off; if a model stays overloaded or is
    retired, moves on to the next model in FALLBACK_MODELS (each model gets its own retry budget)."""
    global MODEL
    retries = retries or RETRIES
    kwargs = {"temperature": 0.3, "max_output_tokens": MAX_OUT}
    if schema is not None:
        kwargs.update(response_mime_type="application/json", response_schema=schema)
    kwargs.update(extra)
    config = types.GenerateContentConfig(**kwargs)
    models = [MODEL] + [m for m in FALLBACK_MODELS if m != MODEL]
    last_msg, last_exc = "", None
    for mi, model in enumerate(models):
        for attempt in range(retries):
            try:
                r = _get_client().models.generate_content(model=model, contents=prompt, config=config)
                if r.text is None:
                    raise RuntimeError("Gemini returned an empty response (it may have been blocked).")
                if model != MODEL:
                    print(f"  [Gemini now using '{model}']", flush=True)
                    MODEL = model                           # remember the model that works
                return r
            except Exception as e:
                last_exc, last_msg = e, str(e)
                if _is_model_missing(last_msg):             # retired / unknown model: go straight to the next one
                    print(f"  [Gemini model '{model}' unavailable]", flush=True)
                    break
                if not any(k in last_msg.upper() for k in RETRIABLE):
                    raise RuntimeError(f"Gemini call failed ({type(e).__name__}) with model '{model}': {last_msg[:400]}") from e
                if attempt == retries - 1:                  # still overloaded after all retries: next model
                    print(f"  [Gemini model '{model}' still overloaded; trying next model]", flush=True)
                    break
                delay = _retry_delay(last_msg, attempt)
                print(f"  [Gemini retry {attempt + 1}/{retries - 1} in {delay:.0f}s] {last_msg[:140]}", flush=True)
                time.sleep(delay)
    hint = _model_hint() if _is_model_missing(last_msg) else ""
    raise RuntimeError(f"Gemini call failed ({type(last_exc).__name__}) on all models {models}: {last_msg[:400]}{hint}") from last_exc


def _strip_fences(text: str) -> str:
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    return re.sub(r"\s*```$", "", text).strip()


def _structured(prompt: str, schema):
    """Ask for JSON and return a validated schema object. Never returns None."""
    last = None
    for _ in range(2):
        r = _generate(prompt, schema)
        parsed = getattr(r, "parsed", None)
        if isinstance(parsed, schema):
            return parsed
        try:
            return schema.model_validate_json(_strip_fences(r.text))
        except Exception as e:                      # malformed or truncated JSON: ask again once
            last = e
    raise RuntimeError(f"Gemini returned JSON that did not match the expected format twice ({str(last)[:200]}).")


def _check_transcript(transcript: str) -> str:
    transcript = (transcript or "").strip()
    if len(transcript.split()) < MIN_WORDS:
        raise ValueError(f"The transcript is too short to work with (need at least {MIN_WORDS} words).")
    return transcript


def ping() -> str:
    """Tiny call used by the app's 'Test Gemini connection' button."""
    return _generate("Reply with the single word OK", retries=1).text.strip()


# ---------- summaries ----------
def summarise_chunked(transcript: str, lang: str = "English") -> str:
    """Map-reduce summary: summarise each chunk (3 in parallel), then combine."""
    transcript = _check_transcript(transcript)
    chunks = fixed_chunks(transcript)
    note = prompts.lang_note(lang)
    with ThreadPoolExecutor(max_workers=3) as ex:
        parts = list(ex.map(lambda c: _generate(prompts.CHUNK_SUMMARY.format(chunk=c) + note).text, chunks))
    return _generate(prompts.COMBINE_SUMMARY.format(parts="\n\n".join(parts)) + note).text


def summarise_single_pass(transcript: str, lang: str = "English") -> str:
    transcript = _check_transcript(transcript)
    return _generate(prompts.SINGLE_PASS_SUMMARY.format(transcript=transcript) + prompts.lang_note(lang)).text


def summarise(transcript: str, mode: str = "auto", lang: str = "English") -> str:
    """auto: single pass up to SINGLE_PASS_MAX_WORDS words (it scored higher for accuracy and conciseness in
    our evaluation), chunked map-reduce for longer transcripts."""
    transcript = _check_transcript(transcript)
    if mode == "chunked" or (mode == "auto" and len(transcript.split()) > SINGLE_PASS_MAX_WORDS):
        return summarise_chunked(transcript, lang)
    return summarise_single_pass(transcript, lang)


# ---------- concepts and quiz ----------
def extract_concepts(transcript: str, lang: str = "English") -> list[dict]:
    transcript = _check_transcript(transcript)
    obj = _structured(prompts.CONCEPTS.format(transcript=transcript) + prompts.lang_note(lang), ConceptList)
    out = [c.model_dump() for c in obj.concepts if c.term.strip() and c.definition.strip()]
    if not out:
        raise RuntimeError("No key concepts were returned. Try again.")
    return out


def _valid_mcq(q: MCQ) -> bool:
    opts = [o.strip().lower() for o in q.options]
    return len(opts) == 4 and all(opts) and len(set(opts)) == 4 and 0 <= q.answer_index <= 3 and bool(q.question.strip())


def generate_quiz(transcript: str, n: int = 8, lang: str = "English") -> list[dict]:
    transcript = _check_transcript(transcript)
    obj = _structured(prompts.QUIZ.format(transcript=transcript, n=n) + prompts.lang_note(lang), Quiz)
    out = []
    for q in obj.questions:
        if _valid_mcq(q):                            # same structural check as our evaluation notebook
            d = q.model_dump()
            d["difficulty"] = d["difficulty"].strip().capitalize() or "Medium"
            out.append(d)
    if not out:
        raise RuntimeError("No valid quiz questions were returned. Try again.")
    return out
