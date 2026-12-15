"""Tiny SQLite store: a result cache (saves Gemini/Whisper work) and per-user lecture history.
The file lives in LL_DATA_DIR (default ./data). On free hosts it survives restarts of the app but not a redeploy."""
import hashlib
import json
import os
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path

DB = Path(os.getenv("LL_DATA_DIR", "data")) / "lecturelens.db"
DB.parent.mkdir(parents=True, exist_ok=True)
MAX_HISTORY = 50


def _db():
    c = sqlite3.connect(DB, timeout=10)
    c.execute("CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, value TEXT, created REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS history(id TEXT PRIMARY KEY, owner TEXT, title TEXT, data TEXT, "
              "created REAL, updated REAL)")
    c.execute("CREATE INDEX IF NOT EXISTS h_owner ON history(owner, updated)")
    return c


def key(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, default=str).encode()).hexdigest()


def cache_get(k: str):
    with closing(_db()) as c:
        row = c.execute("SELECT value FROM cache WHERE key=?", (k,)).fetchone()
    return json.loads(row[0]) if row else None


def cache_put(k: str, value) -> None:
    with closing(_db()) as c, c:
        c.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)", (k, json.dumps(value, ensure_ascii=False), time.time()))


def _owner(code: str) -> str:
    code = (code or "").strip()
    if len(code) < 3:
        raise ValueError("Your code must be at least 3 characters.")
    return hashlib.sha256(("lecture-lens:" + code).encode()).hexdigest()[:24]


def history_list(code: str) -> list[dict]:
    with closing(_db()) as c:
        rows = c.execute("SELECT id, title, updated, data FROM history WHERE owner=? ORDER BY updated DESC",
                         (_owner(code),)).fetchall()
    return [{"id": i, "title": t, "updated": u, "has_notes": bool(json.loads(d).get("summary"))} for i, t, u, d in rows]


def history_get(code: str, hid: str):
    with closing(_db()) as c:
        row = c.execute("SELECT title, data FROM history WHERE id=? AND owner=?", (hid, _owner(code))).fetchone()
    return {"title": row[0], "data": json.loads(row[1])} if row else None


def history_save(code: str, hid: str | None, title: str, data: dict) -> str:
    owner, now = _owner(code), time.time()
    with closing(_db()) as c, c:
        exists = hid and c.execute("SELECT 1 FROM history WHERE id=? AND owner=?", (hid, owner)).fetchone()
        if exists:
            c.execute("UPDATE history SET title=?, data=?, updated=? WHERE id=?",
                      (title, json.dumps(data, ensure_ascii=False), now, hid))
        else:
            hid = uuid.uuid4().hex[:10]
            c.execute("INSERT INTO history VALUES (?,?,?,?,?,?)",
                      (hid, owner, title, json.dumps(data, ensure_ascii=False), now, now))
            c.execute("DELETE FROM history WHERE owner=? AND id NOT IN "
                      "(SELECT id FROM history WHERE owner=? ORDER BY updated DESC LIMIT ?)", (owner, owner, MAX_HISTORY))
    return hid


def history_delete(code: str, hid: str) -> None:
    with closing(_db()) as c, c:
        c.execute("DELETE FROM history WHERE id=? AND owner=?", (hid, _owner(code)))


def history_rename(code: str, hid: str, title: str) -> None:
    """Change a saved lecture's title. Leaves `updated` alone so the list order does not change."""
    title = (title or "").strip()[:120]
    if not title:
        raise ValueError("The name cannot be empty.")
    with closing(_db()) as c, c:
        c.execute("UPDATE history SET title=? WHERE id=? AND owner=?", (title, hid, _owner(code)))
