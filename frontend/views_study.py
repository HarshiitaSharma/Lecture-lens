"""Study side of the app: generate button, stats, summary, key concepts, quiz, download.   OWNER: Diksha

All functions take the Streamlit session state `ss` (keys: transcript, summary, concepts, quiz,
quiz_ver, quiz_checked; see api.init_state).
"""
import re

import streamlit as st

import api
from theme import chip, empty_state, esc, html, stat_tile

CONCEPT_TONES = ("mint", "peach", "butter", "sky", "rose")


# ---------- generate + stats ----------
def render_generate(ss) -> None:
    again = bool(ss.summary)
    left, right = st.columns([3, 1.4], vertical_alignment="center")
    with left:
        html(f"""
        <div class="ll-card mint" style="margin:0">
          <h4>{"Want a fresh take?" if again else "Your transcript is ready"}</h4>
          <p>{"Regenerate the summary, concepts and quiz." if again else
              "Generate a summary, key concepts and a quiz from it."}</p>
        </div>""")
    with right:
        clicked = st.button("Regenerate" if again else "Generate study material", type="primary",
                            use_container_width=True)
    if not clicked:
        return
    steps = [("Summarising the lecture...", "summary", "/summary", "summary"),
             ("Extracting key concepts...", "concepts", "/concepts", "concepts"),
             ("Writing quiz questions...", "quiz", "/quiz", "questions")]
    with st.status("Generating study material...", expanded=True) as status:
        try:
            for label, attr, path, field in steps:
                st.write(label)
                setattr(ss, attr, api.post(path, json={"transcript": ss.transcript},
                                           params={"lang": ss.notes_lang, "fresh": again})[field])
            ss.quiz_ver += 1
            ss.quiz_checked = False
            api.save_history(ss)
            status.update(label="Study material ready", state="complete", expanded=False)
            done = True
        except Exception as e:
            done = False
            status.update(label="Generation failed", state="error")
            st.error(f"Generation failed: {e}")
    if done:
        st.rerun()   # refresh the step tracker and tabs


def _lecture_minutes(transcript: str):
    stamps = re.findall(r"\[(\d+):(\d{2}):(\d{2})\]", transcript or "")
    if not stamps:
        return None
    h, m, s = map(int, stamps[-1])
    return max(1, round((h * 3600 + m * 60 + s) / 60))


def render_stats(ss) -> None:
    mins = _lecture_minutes(ss.transcript)
    tiles = [
        stat_tile("Words", f"{len((ss.transcript or '').split()):,}", "sky"),
        stat_tile("Length", f"~{mins} min" if mins else "n/a", "butter"),
        stat_tile("Key concepts", len(ss.concepts) if ss.concepts else "-", "peach"),
        stat_tile("Quiz questions", len(ss.quiz) if ss.quiz else "-", "mint"),
    ]
    html(f'<div class="ll-stats">{"".join(tiles)}</div>')


# ---------- summary ----------
def render_summary(ss) -> None:
    if not ss.summary:
        return empty_state("Your summary will appear here once you generate study material.")
    with st.container(key="summary_card"):
        st.markdown(ss.summary)
    from backend import export
    title = ss.source or "Lecture notes"
    c1, c2, c3 = st.columns(3)
    c1.download_button("Download Word (.docx)", export.docx_bytes(title, ss.summary, ss.concepts, ss.quiz),
                       file_name="lecture_notes.docx", use_container_width=True,
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    try:
        c2.download_button("Download PDF", export.pdf_bytes(title, ss.summary, ss.concepts, ss.quiz),
                           file_name="lecture_notes.pdf", mime="application/pdf", use_container_width=True)
    except ValueError:
        c2.button("PDF (Latin scripts only)", disabled=True, use_container_width=True,
                  help="PDF export cannot draw this language. Use the Word file.")
    notes = f"# Lecture notes\n\n{ss.summary}\n\n## Key concepts\n" + "\n".join(
        f"- **{c['term']}** ({c['timestamp']}): {c['definition']}" for c in (ss.concepts or []))
    c3.download_button("Download Markdown", notes, file_name="lecture_notes.md", use_container_width=True)


# ---------- key concepts ----------
def render_concepts(ss) -> None:
    if not ss.concepts:
        return empty_state("Key concepts will appear here once you generate study material.")
    cards = "".join(
        f'<div class="ll-concept ll-{CONCEPT_TONES[i % len(CONCEPT_TONES)]}">'
        f'<div class="ll-card-top"><h4>{esc(c["term"])}</h4>{chip(c["timestamp"], "white")}</div>'
        f'<p>{esc(c["definition"])}</p></div>'
        for i, c in enumerate(ss.concepts))
    html(f'<div class="ll-cgrid">{cards}</div>')


# ---------- quiz ----------
def _qkey(ss, i: int) -> str:
    return f"quiz{ss.quiz_ver}_{i}"


def render_quiz(ss) -> None:
    qs = ss.quiz
    if not qs:
        return empty_state("Your quiz will appear here once you generate study material.")
    checked = ss.quiz_checked
    score = sum(1 for i, q in enumerate(qs) if ss.get(_qkey(ss, i)) == q["answer_index"])

    if checked:
        left, right = st.columns([4, 1], vertical_alignment="center")
        with left:
            html(f'<div class="ll-score"><span class="big">{score} / {len(qs)}</span>'
                 f'<span>{"Great work!" if score >= 0.7 * len(qs) else "Good start. Check the explanations below and try again."}</span></div>')
        with right:
            if st.button("Try again", use_container_width=True):
                ss.quiz_ver += 1
                ss.quiz_checked = False
                st.rerun()

    diff_tone = {"easy": "mint", "medium": "butter", "hard": "rose"}
    for i, q in enumerate(qs):
        opts = q["options"]
        with st.container(key=f"qcard_{i}"):
            html(f'<div class="ll-qhead"><span class="ll-qnum">{i + 1}</span>'
                 f'{chip(q["difficulty"], diff_tone.get(q["difficulty"].lower(), "sky"))}'
                 f'{chip(q["timestamp"], "sky")}</div><div class="ll-qtext">{esc(q["question"])}</div>')
            choice = st.radio(f"Question {i + 1}", list(range(len(opts))), index=None, key=_qkey(ss, i),
                              format_func=lambda j, o=opts: f"{'ABCD'[j]}.  {o[j]}",
                              disabled=checked, label_visibility="collapsed")
            if checked:
                ok = choice == q["answer_index"]
                right_txt = f"{'ABCD'[q['answer_index']]}.  {opts[q['answer_index']]}"
                head = "Correct." if ok else ("Not quite." if choice is not None else "Skipped.")
                html(f'<div class="ll-result {"ok" if ok else "no"}"><b>{head}</b> '
                     f'{"" if ok else "Answer: " + esc(right_txt) + ". "}{esc(q["explanation"])} '
                     f'{chip(q["timestamp"], "white")}</div>')

    if not checked:
        answered = sum(1 for i in range(len(qs)) if ss.get(_qkey(ss, i)) is not None)
        if st.button(f"Check answers ({answered}/{len(qs)} answered)", type="primary"):
            ss.quiz_checked = True
            st.rerun()
