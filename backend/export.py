"""Study notes as Word (.docx) or PDF. The PDF uses built-in fonts, so it only supports Latin-script text;
for Hindi, Punjabi and other scripts use the Word file."""
import re

from docx import Document

_BOLD = re.compile(r"\*\*(.+?)\*\*")
_PUNCT = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-",
          "\u2026": "...", "\u2022": "-", "\u00a0": " ", "\u2192": "->"}


def _blocks(md: str):
    """Very small Markdown reader: yields (kind, level, text) for headings, bullets and paragraphs."""
    for line in (md or "").splitlines():
        if not line.strip():
            continue
        h = re.match(r"^(#{1,4})\s+(.*)", line)
        b = re.match(r"^\s*[-*\u2022]\s+(.*)", line)
        if h:
            yield "h", len(h.group(1)), h.group(2).replace("**", "").strip()
        elif b:
            yield "li", 0, b.group(1).strip()
        else:
            yield "p", 0, line.strip()


def _sections(title, summary, concepts, quiz):
    """One neutral structure used by both writers: list of (kind, level, text)."""
    out = [("title", 0, title or "Lecture notes"), ("h", 1, "Summary")]
    out += [(k, min(l + 1, 4) if k == "h" else l, t) for k, l, t in _blocks(summary)]
    if concepts:
        out.append(("h", 1, "Key concepts"))
        out += [("li", 0, f"**{c['term']}** ({c['timestamp']}): {c['definition']}") for c in concepts]
    if quiz:
        out.append(("h", 1, "Practice quiz"))
        for i, q in enumerate(quiz, 1):
            out.append(("p", 0, f"**{i}. {q['question']}**"))
            out += [("opt", 0, f"{'ABCD'[j]}. {o}") for j, o in enumerate(q["options"])]
            out.append(("ans", 0, f"Answer: {'ABCD'[q['answer_index']]}. {q['explanation']} ({q['timestamp']})"))
    return out


def to_docx(title, summary, concepts=None, quiz=None) -> Document:
    d = Document()
    for kind, lvl, text in _sections(title, summary, concepts, quiz):
        if kind == "title":
            d.add_heading(text, 0)
        elif kind == "h":
            d.add_heading(text, lvl)
        else:
            p = d.add_paragraph(style="List Bullet" if kind == "li" else None)
            if kind == "opt":
                p.paragraph_format.left_indent = 360000
            for i, part in enumerate(_BOLD.split(text)):   # odd parts were between ** **
                if part:
                    r = p.add_run(part)
                    r.bold = bool(i % 2)
                    r.italic = kind == "ans"
    return d


def docx_bytes(*a, **k) -> bytes:
    import io
    buf = io.BytesIO()
    to_docx(*a, **k).save(buf)
    return buf.getvalue()


def _latin(s: str) -> str:
    for k, v in _PUNCT.items():
        s = s.replace(k, v)
    return s.encode("latin-1").decode("latin-1")          # raises UnicodeEncodeError for other scripts


def pdf_bytes(title, summary, concepts=None, quiz=None) -> bytes:
    """Raises ValueError when the text uses a script the built-in PDF fonts cannot draw."""
    from fpdf import FPDF
    try:
        secs = [(k, l, _latin(t)) for k, l, t in _sections(title, summary, concepts, quiz)]
    except UnicodeEncodeError:
        raise ValueError("PDF export supports Latin-script text only. Use the Word file for this language.")
    pdf = FPDF()
    pdf.set_auto_page_break(True, 15)
    pdf.add_page()
    nl = dict(new_x="LMARGIN", new_y="NEXT")
    for kind, lvl, text in secs:
        if kind == "title":
            pdf.set_font("helvetica", "B", 20); pdf.multi_cell(0, 10, text, **nl); pdf.ln(2)
        elif kind == "h":
            pdf.ln(3); pdf.set_font("helvetica", "B", {1: 15, 2: 13}.get(lvl, 11)); pdf.multi_cell(0, 8, text, **nl)
        else:
            pdf.set_font("helvetica", "I" if kind == "ans" else "", 11)
            pdf.set_x(pdf.l_margin + {"li": 4, "opt": 6}.get(kind, 0))
            pdf.multi_cell(0, 6, ("- " if kind == "li" else "") + text, markdown=True, **nl)
            if kind == "ans":
                pdf.ln(2)
    return bytes(pdf.output())
