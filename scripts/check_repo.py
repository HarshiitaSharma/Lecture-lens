"""Pre-flight checks. Run from the repo root:
    python scripts/check_repo.py            # before deploying: files present, no leaked secrets
    python scripts/check_repo.py --final    # before SUBMITTING: also fails if README placeholders remain
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
final = "--final" in sys.argv
problems, todos = [], []

# 1) required files
for f in ["frontend/app.py", "backend/main.py", "backend/transcribe.py", "backend/llm.py",
          "requirements.txt", "packages.txt", "README.md", "docs/architecture.png"]:
    if not (ROOT / f).exists():
        problems.append(f"missing file: {f}")
if (ROOT / "packages.txt").exists() and "ffmpeg" not in (ROOT / "packages.txt").read_text():
    problems.append("packages.txt must contain 'ffmpeg'")

# 2) leaked secrets in any text file
patterns = {"Google API key": r"AIza[0-9A-Za-z_\-]{30,}", "Hugging Face token": r"hf_[A-Za-z0-9]{30,}"}
skip_dirs = {".git", ".venv", "__pycache__", "node_modules"}
for path in ROOT.rglob("*"):
    if path.is_dir() or any(part in skip_dirs for part in path.parts) or path.suffix in {".png", ".zip", ".wav", ".mp3", ".mp4"}:
        continue
    if path.name == ".env":
        problems.append(".env file present: do NOT commit it (it is in .gitignore, but check your upload)")
        continue
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue
    for label, pat in patterns.items():
        if re.search(pat, text):
            problems.append(f"possible {label} inside {path.relative_to(ROOT)}: remove it and create a NEW key")

# 3) README placeholders
readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").exists() else ""
marks = [r"<ADD[^>]*>", r"<FILL[^>]*>", r"\(Edit this", r"\(Edit to match", r"\bTODO\b", r"\bTBD\b"]
for n, line in enumerate(readme.splitlines(), 1):
    if any(re.search(m, line) for m in marks):
        todos.append(f"README.md line {n}: {line.strip()[:110]}")
if "streamlit.app" not in readme:
    todos.append("README.md: no live URL (*.streamlit.app) found")

print("== Problems (must fix) ==" if problems else "== No file/secret problems ==")
for p in problems: print("  FAIL", p)
print(f"== README to-do ({len(todos)}) ==" if todos else "== README has no placeholders ==")
for t in todos: print("  TODO", t)
if problems or (final and todos):
    print("\nNOT READY"); sys.exit(1)
print("\nREADY" if not todos else "\nOK to deploy (finish the README to-dos before submitting)")
