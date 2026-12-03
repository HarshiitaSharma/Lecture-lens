"""Gemini wrapper: summaries, concepts, quiz. Model name comes from GEMINI_MODEL."""
import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from . import prompts
from .chunking import fixed_chunks

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
TIMEOUT_MS = int(os.getenv("GEMINI_TIMEOUT_MS", "90000"))   # per-request timeout, so a call can never hang forever
RETRIES = int(os.getenv("GEMINI_RETRIES", "5"))
# Errors worth retrying: rate limits, server overload, timeouts. Anything else (bad key, wrong model name) fails at once.
RETRIABLE = ("429", "RESOURCE_EXHAUSTED", "500", "502", "503", "504", "UNAVAILABLE",
             "DEADLINE", "TIMEOUT", "TIMED OUT", "OVERLOADED", "CONNECTION")
_client = None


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
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                               http_options=types.HttpOptions(timeout=TIMEOUT_MS))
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
        return min(float(m.group(1)) + 2, 90)
    return min(5 * 2 ** attempt, 60)


def _generate(prompt: str, schema=None, retries: int | None = None):
    retries = retries or RETRIES
    kwargs = {"temperature": 0.3}
    if schema is not None:
        kwargs.update(response_mime_type="application/json", response_schema=schema)
    config = types.GenerateContentConfig(**kwargs)
    for attempt in range(retries):
        try:
            r = _get_client().models.generate_content(model=MODEL, contents=prompt, config=config)
            if r.text is None:
                raise RuntimeError("Gemini returned an empty response (it may have been blocked).")
            return r
        except Exception as e:
            msg = str(e)
            if attempt == retries - 1 or not any(k in msg.upper() for k in RETRIABLE):
                hint = _model_hint() if "404" in msg or "NOT_FOUND" in msg.upper() else ""
                raise RuntimeError(f"Gemini call failed ({type(e).__name__}) with model '{MODEL}': {msg[:400]}{hint}") from e
            delay = _retry_delay(msg, attempt)
            print(f"  [Gemini retry {attempt + 1}/{retries - 1} in {delay:.0f}s] {msg[:140]}", flush=True)
            time.sleep(delay)


def summarise_chunked(transcript: str) -> str:
    """Map-reduce summary: summarise each chunk, then combine."""
    parts = [
        _generate(prompts.CHUNK_SUMMARY.format(chunk=c)).text
        for c in fixed_chunks(transcript)
    ]
    return _generate(prompts.COMBINE_SUMMARY.format(parts="\n\n".join(parts))).text


def summarise_single_pass(transcript: str) -> str:
    """Baseline for evaluation: one call with the whole transcript."""
    return _generate(prompts.SINGLE_PASS_SUMMARY.format(transcript=transcript)).text


def extract_concepts(transcript: str) -> list[dict]:
    r = _generate(prompts.CONCEPTS.format(transcript=transcript), schema=ConceptList)
    return [c.model_dump() for c in r.parsed.concepts]


def generate_quiz(transcript: str, n: int = 8) -> list[dict]:
    r = _generate(prompts.QUIZ.format(transcript=transcript, n=n), schema=Quiz)
    return [q.model_dump() for q in r.parsed.questions]
