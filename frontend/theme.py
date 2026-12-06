"""Look and feel: pastel palette (cream, mint, peach, butter, sky, rose; no purple), global CSS and
small HTML helpers shared by every view.   OWNER: Diksha

Helpers return HTML strings; views pass them to st.markdown(..., unsafe_allow_html=True) via `html()`.
Always pass user / model text through `esc()` before putting it in HTML.
"""
import html as _html

import streamlit as st

TONES = ("mint", "peach", "butter", "sky", "rose")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Fraunces:opsz,wght@9..144,600&display=swap');
:root{
  --bg:#FBF7F0; --surface:#FFFFFF; --ink:#26332F; --muted:#66756F; --line:#E7E0D3;
  --mint:#D5EBE2;  --mint-ink:#245B4C;  --mint-strong:#8CC9B6;
  --peach:#FBDFCF; --peach-ink:#8A4A2B;
  --butter:#FAF0C4; --butter-ink:#76601B;
  --sky:#D6E9F4;   --sky-ink:#2D617F;
  --rose:#F7D8DE;  --rose-ink:#8A4254;
  --radius:18px;
}
html, body, [class*="css"], .stApp { font-family:'DM Sans', system-ui, sans-serif; color:var(--ink); }
.stApp { background:var(--bg); }
#MainMenu, footer { visibility:hidden; }
header[data-testid="stHeader"] { background:transparent; }
.block-container { max-width:1080px; padding-top:1.6rem; padding-bottom:4rem; }

/* ---------- hero ---------- */
.ll-hero{
  background:linear-gradient(120deg,#D5EBE2 0%,#FAF0C4 55%,#FBDFCF 100%);
  border-radius:26px; padding:2.4rem 2.4rem 2rem; margin-bottom:1.1rem; position:relative; overflow:hidden;
}
.ll-hero:after{ content:""; position:absolute; right:-60px; top:-60px; width:220px; height:220px;
  border-radius:50%; background:rgba(255,255,255,.45); }
.ll-hero:before{ content:""; position:absolute; right:90px; bottom:-90px; width:170px; height:170px;
  border-radius:50%; background:rgba(214,233,244,.7); }
.ll-eyebrow{ font-size:.78rem; letter-spacing:.14em; text-transform:uppercase; font-weight:700; color:var(--mint-ink); }
.ll-hero h1{ font-family:'Fraunces', Georgia, serif; font-weight:600; font-size:2.5rem; line-height:1.12;
  margin:.35rem 0 .6rem; color:var(--ink); padding:0; position:relative; z-index:1; }
.ll-hero p{ font-size:1.05rem; color:#40504B; max-width:560px; margin:0 0 1rem; position:relative; z-index:1; }
.ll-hero .ll-chips{ position:relative; z-index:1; }

/* ---------- chips / tiles / cards ---------- */
.ll-chip{ display:inline-block; padding:.2rem .7rem; margin:0 .35rem .3rem 0; border-radius:999px;
  font-size:.78rem; font-weight:700; letter-spacing:.01em; }
.ll-mint{ background:var(--mint); color:var(--mint-ink); }
.ll-peach{ background:var(--peach); color:var(--peach-ink); }
.ll-butter{ background:var(--butter); color:var(--butter-ink); }
.ll-sky{ background:var(--sky); color:var(--sky-ink); }
.ll-rose{ background:var(--rose); color:var(--rose-ink); }
.ll-chip.ll-white{ background:rgba(255,255,255,.75); color:#40504B; }

.ll-steps{ display:flex; gap:.6rem; margin:.2rem 0 1.2rem; flex-wrap:wrap; }
.ll-step{ display:flex; align-items:center; gap:.55rem; padding:.45rem .95rem .45rem .5rem; border-radius:999px;
  background:var(--surface); border:1px solid var(--line); color:var(--muted); font-weight:500; font-size:.9rem; }
.ll-step .n{ width:1.6rem; height:1.6rem; border-radius:50%; display:grid; place-items:center;
  background:#EFE9DD; color:var(--muted); font-size:.8rem; font-weight:700; }
.ll-step.done{ color:var(--mint-ink); border-color:var(--mint-strong); }
.ll-step.done .n{ background:var(--mint-strong); color:#17382F; }
.ll-step.now{ background:var(--butter); border-color:#EEDB93; color:var(--butter-ink); }
.ll-step.now .n{ background:#F2D96B; color:#5C4A0E; }

.ll-stats{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:.8rem; margin:.4rem 0 1.2rem; }
.ll-stat{ border-radius:var(--radius); padding:.9rem 1.1rem; }
.ll-stat .v{ font-family:'Fraunces', Georgia, serif; font-size:1.7rem; font-weight:600; line-height:1.1; }
.ll-stat .l{ font-size:.78rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase; opacity:.8; margin-top:.2rem; }

.ll-card{ background:var(--surface); border:1px solid var(--line); border-radius:var(--radius);
  padding:1.1rem 1.25rem; margin-bottom:.9rem; }
.ll-card.mint{ background:#F1F9F5; border-color:#CFE6DC; }
.ll-card h4{ margin:0 0 .35rem; font-size:1.02rem; color:var(--ink); }
.ll-card p{ margin:0; color:#43524D; line-height:1.55; }
.ll-card-top{ display:flex; justify-content:space-between; align-items:center; gap:.6rem; margin-bottom:.35rem; }

.ll-cgrid{ display:grid; grid-template-columns:repeat(auto-fill,minmax(310px,1fr)); gap:.9rem; }
.ll-concept{ border-radius:var(--radius); padding:1.05rem 1.2rem; border:1px solid rgba(0,0,0,.04); }
.ll-concept h4{ font-family:'Fraunces', Georgia, serif; font-weight:600; font-size:1.08rem; margin:0 0 .4rem; }
.ll-concept p{ margin:0; font-size:.93rem; line-height:1.5; color:#34433E; }

.ll-qhead{ display:flex; align-items:center; gap:.6rem; flex-wrap:wrap; margin-bottom:.45rem; }
.ll-qnum{ width:2rem; height:2rem; border-radius:50%; background:var(--mint-strong); color:#17382F;
  display:grid; place-items:center; font-weight:700; flex:none; }
.ll-qtext{ font-weight:700; font-size:1.02rem; line-height:1.4; margin-bottom:.3rem; }
.ll-result{ border-radius:14px; padding:.75rem 1rem; margin:.3rem 0 .2rem; font-size:.93rem; line-height:1.5; }
.ll-result.ok{ background:var(--mint); color:var(--mint-ink); }
.ll-result.no{ background:var(--rose); color:var(--rose-ink); }
.ll-score{ border-radius:var(--radius); padding:1.1rem 1.4rem; margin-bottom:1rem; display:flex;
  align-items:center; gap:1rem; background:var(--butter); color:var(--butter-ink); }
.ll-score .big{ font-family:'Fraunces', Georgia, serif; font-size:2.2rem; font-weight:600; }

.ll-empty{ text-align:center; padding:2.2rem 1rem; color:var(--muted); background:var(--surface);
  border:1.5px dashed #DCD3C2; border-radius:var(--radius); }
.ll-foot{ text-align:center; color:var(--muted); font-size:.82rem; margin-top:2.5rem; }

/* ---------- native widgets ---------- */
h2, h3 { font-family:'Fraunces', Georgia, serif !important; font-weight:600 !important; }
[data-testid="stFileUploaderDropzone"]{ background:#F1F9F5; border:2px dashed var(--mint-strong); border-radius:var(--radius); }
[data-testid="stFileUploaderDropzone"] button{ border-radius:999px; }

.stButton > button, .stDownloadButton > button{
  border-radius:999px; font-weight:700; padding:.55rem 1.4rem; border:1px solid var(--line); background:var(--surface); color:var(--ink); }
.stButton > button:hover, .stDownloadButton > button:hover{ border-color:var(--mint-strong); color:var(--mint-ink); }
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"]{
  background:var(--mint-strong) !important; color:#17382F !important; border:1px solid #7DBBA8 !important; }
.stButton > button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover{ background:#7DBBA8 !important; }

.stTabs [data-baseweb="tab-list"]{ gap:.4rem; border-bottom:none; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"]{ display:none; }
.stTabs [data-baseweb="tab"]{ border-radius:999px; padding:.45rem 1.1rem; background:#F0EADF; color:var(--muted); font-weight:700; height:auto; }
.stTabs [aria-selected="true"]{ background:var(--peach); color:var(--peach-ink); }

[data-testid="stExpander"]{ background:var(--surface); border:1px solid var(--line); border-radius:var(--radius); }
[data-testid="stExpander"] summary{ font-weight:500; }
[data-testid="stStatus"], [data-testid="stStatusWidget"]{ border-radius:var(--radius); }
[data-testid="stAlert"]{ border-radius:14px; }
.st-key-summary_card, .st-key-transcript_card{ background:var(--surface); border:1px solid var(--line);
  border-radius:var(--radius); padding:1.2rem 1.5rem; }
.st-key-summary_card li{ margin-bottom:.25rem; }
div[class*="st-key-qcard"]{ background:var(--surface); border:1px solid var(--line); border-radius:var(--radius);
  padding:1rem 1.25rem .6rem; margin-bottom:.8rem; }
div[class*="st-key-qcard"] [role="radiogroup"] label{ background:#FAF7F1; border:1px solid var(--line);
  border-radius:12px; padding:.45rem .8rem; margin-bottom:.3rem; width:100%; }
div[class*="st-key-qcard"] [role="radiogroup"] label:hover{ background:var(--mint); border-color:var(--mint-strong); }
@media (max-width:640px){ .ll-hero{ padding:1.6rem 1.3rem; } .ll-hero h1{ font-size:1.8rem; } }
</style>
"""


def inject() -> None:
    """Call once at the top of the app, after st.set_page_config."""
    st.markdown(CSS, unsafe_allow_html=True)


def esc(text) -> str:
    # "$" is escaped too: st.markdown would otherwise treat $...$ as LaTeX
    return _html.escape(str(text if text is not None else "")).replace("$", "&#36;")


def html(markup: str) -> None:
    """Render an HTML snippet. Lines are joined so Markdown never treats indented HTML as a code block."""
    st.markdown(" ".join(line.strip() for line in markup.splitlines() if line.strip()), unsafe_allow_html=True)


def chip(text, tone: str = "mint") -> str:
    return f'<span class="ll-chip ll-{tone}">{esc(text)}</span>'


def stat_tile(label: str, value, tone: str = "mint") -> str:
    return (f'<div class="ll-stat ll-{tone}"><div class="v">{esc(value)}</div>'
            f'<div class="l">{esc(label)}</div></div>')


def empty_state(message: str) -> None:
    html(f'<div class="ll-empty">{esc(message)}</div>')
