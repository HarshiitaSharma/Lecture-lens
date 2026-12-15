"""Input side of the app: hero banner, progress steps, upload / paste, transcript tab.   OWNER: Harshita"""
import streamlit as st

import api
from theme import chip, esc, html


def render_hero() -> None:
    html(f"""
    <div class="ll-hero">
      <div class="ll-eyebrow">Lecture Lens</div>
      <h1>Turn any lecture into study notes</h1>
      <p>Upload a recording and get a transcript, a clear summary, key concepts and a practice quiz.</p>
      <div class="ll-chips">
        {chip("MP4", "white")}{chip("MP3", "white")}{chip("WAV", "white")}{chip("M4A", "white")}{chip("YouTube link", "white")}{chip("up to 60 minutes", "peach")}
      </div>
    </div>
    """)


def render_steps(ss) -> None:
    if not ss.transcript:
        states = ["now", "", ""]
    elif not ss.summary:
        states = ["done", "now", ""]
    else:
        states = ["done", "done", "now"]
    labels = ["Add your lecture", "Generate material", "Review and practise"]
    items = "".join(
        f'<div class="ll-step {s}"><span class="n">{"&#10003;" if s == "done" else i}</span>{esc(t)}</div>'
        for i, (s, t) in enumerate(zip(states, labels), 1))
    html(f'<div class="ll-steps">{items}</div>')


def render_input(ss) -> None:
    """Upload box + paste option. Sets ss.transcript."""
    c1, c2 = st.columns(2)
    c1.selectbox("Lecture language", list(api.LANGS), key="lecture_lang",
                 help="The language spoken in an uploaded recording. YouTube links detect it automatically.")
    c2.selectbox("Write notes in", [x for x in api.LANGS if x != "Auto-detect"], key="notes_lang",
                 help="Summary, key concepts and quiz are written in this language, translated if needed.")
    if ss.lecture_lang not in ("English", "Auto-detect"):
        st.caption("Tip: Whisper's small model understands Hindi, Punjabi and other languages much better than "
                   "base. Set WHISPER_MODEL=small in your secrets.")
    up = st.file_uploader("Upload a lecture", label_visibility="collapsed",
                          type=["mp4", "mkv", "webm", "mp3", "wav", "m4a"],
                          help="MP4, MKV, WEBM, MP3, WAV or M4A, up to 60 minutes")
    if up and st.button("Upload and transcribe", type="primary"):
        api.reset_results(ss)
        try:
            api.set_transcript(ss, api.transcribe_upload(up, api.LANGS[ss.lecture_lang]), up.name)
            st.toast("Transcript ready")
            st.rerun()
        except Exception as e:
            st.error(f"Transcription failed: {e}")

    link = st.text_input("Or add a YouTube link", placeholder="https://www.youtube.com/watch?v=...",
                         help="Public videos only. The first 60 minutes are transcribed.")
    if st.button("Transcribe link") and link.strip():
        api.reset_results(ss)
        try:
            with st.spinner("Transcribing the video. This can take a few minutes..."):
                text = api.post("/youtube", json={"url": link.strip()}, timeout=1500)["transcript"]
            api.set_transcript(ss, text, "YouTube: " + link.strip())
            st.rerun()
        except Exception as e:
            st.error(f"Could not transcribe the link: {e}")

    with st.expander("Or paste a transcript instead (for testing)"):
        pasted = st.text_area("Transcript with [HH:MM:SS] lines", height=150, label_visibility="collapsed",
                              placeholder="[00:00:05] Today we will study how neural networks learn...")
        if st.button("Use pasted transcript") and pasted.strip():
            api.reset_results(ss)
            api.set_transcript(ss, pasted.strip(), "Pasted transcript")
            st.rerun()


def render_transcript(ss) -> None:
    with st.container(key="transcript_card"):
        st.text(ss.transcript)
