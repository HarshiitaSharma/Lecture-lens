"""YouTube link -> timestamped transcript. Gemini reads the public video itself, so nothing is downloaded."""
import re

from google.genai import types

from . import audio, llm

_LINK = re.compile(
    r"^(?:https?://)?(?:www\.|m\.)?(?:youtube\.com/(?:watch\?(?:\S*?&)?v=|shorts/|live/|embed/)|youtu\.be/)"
    r"([A-Za-z0-9_-]{11})(?:[?&#/]\S*)?$")
_LINE = re.compile(r"^\[?(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\]?\s*(.+)$")

PROMPT = """Transcribe the speech in this lecture video word for word, in the language spoken.
Write one line for about every 30 seconds, in exactly this form: [HH:MM:SS] text
Do not summarise, translate or add headings. If there is no speech, reply NO_SPEECH."""


def normalise_url(url: str) -> str:
    m = _LINK.match((url or "").strip())
    if not m:
        raise ValueError("That does not look like a YouTube video link.")
    return f"https://www.youtube.com/watch?v={m.group(1)}"


def clean(text: str) -> str:
    """Keep only timestamped lines and force the [HH:MM:SS] form the rest of the app expects."""
    lines = []
    for raw in (text or "").splitlines():
        m = _LINE.match(raw.strip())
        if m:
            h, mins, s, words = m.groups()
            total = int(h or 0) * 3600 + int(mins) * 60 + int(s)
            lines.append(f"[{total // 3600:02d}:{total % 3600 // 60:02d}:{total % 60:02d}] {words}")
    return "\n".join(lines)


def transcript(url: str) -> str:
    video = types.Part(
        file_data=types.FileData(file_uri=normalise_url(url)),
        video_metadata=types.VideoMetadata(end_offset=f"{audio.MAX_SECONDS}s"))  # same limit as uploads
    r = llm._generate(
        [video, types.Part(text=PROMPT)], retries=2,
        max_output_tokens=65536,                       # room for an hour of speech
        media_resolution="MEDIA_RESOLUTION_LOW",       # we need the audio, so spend few tokens on frames
        http_options=types.HttpOptions(timeout=600_000))
    if "MAX_TOKENS" in str(r.candidates[0].finish_reason if r.candidates else ""):
        raise RuntimeError("The transcript was cut off. Try a shorter video.")
    out = clean(r.text)
    if not out:
        raise RuntimeError("No speech could be transcribed from this video.")
    return out
