"""Local records for feedback, analytics and knowledge gaps (SQLite, standard library only)."""
import sqlite3
from contextlib import closing
from datetime import datetime
from src import config as c

SCHEMA = """
CREATE TABLE IF NOT EXISTS turns(id TEXT PRIMARY KEY, conversation TEXT, at TEXT, question TEXT,
  lang TEXT, kind TEXT, category TEXT);
CREATE TABLE IF NOT EXISTS feedback(message_id TEXT PRIMARY KEY, conversation TEXT, at TEXT, helpful INTEGER);
CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, conversation TEXT, at TEXT, category TEXT);
CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY, owner TEXT, at TEXT, title TEXT, data TEXT);
"""


def _run(sql, args=()):
    c.LOGS.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(c.LOGS / "ines.db", timeout=10)) as db, db:
        db.executescript(SCHEMA)
        return db.execute(sql, args).fetchall()


def _now():
    return datetime.now().isoformat(timespec="seconds")


def record_turn(message_id, conversation, question, lang, kind, category):
    """The caller must pass a question that is already masked."""
    _run("INSERT OR IGNORE INTO turns VALUES(?,?,?,?,?,?,?)",
         (message_id, conversation, _now(), question[:300], lang, kind, category))


def record_feedback(message_id, conversation, helpful):
    """One vote per answer: a second vote for the same answer is ignored."""
    _run("INSERT OR IGNORE INTO feedback VALUES(?,?,?,?)", (message_id, conversation, _now(), int(helpful)))


def record_ticket(ticket_id, conversation, category):
    _run("INSERT OR IGNORE INTO tickets VALUES(?,?,?,?)", (ticket_id, conversation, _now(), category))


def save_chat(owner, chat_id, title, data):
    """Keeps the first date. A chat can only be updated by its owner."""
    _run("INSERT INTO chats VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, "
         "data=excluded.data WHERE owner=excluded.owner", (chat_id, owner, _now(), title, data))


def chats(owner):
    """(id, date, title), newest first."""
    return _run("SELECT id, at, title FROM chats WHERE owner=? ORDER BY at DESC, rowid DESC", (owner,))


def load_chat(owner, chat_id):
    found = _run("SELECT data FROM chats WHERE id=? AND owner=?", (chat_id, owner))
    return found[0][0] if found else None


def rows(table):
    assert table in ("turns", "feedback", "tickets")
    names = [r[1] for r in _run(f"PRAGMA table_info({table})")]
    return [dict(zip(names, r)) for r in _run(f"SELECT * FROM {table} ORDER BY at")]


def summary():
    """Every figure is computed from stored records."""
    turns, votes, tickets = rows("turns"), rows("feedback"), rows("tickets")
    chats = {t["conversation"] for t in turns}
    asked = [t for t in turns if t["kind"] not in ("chat", "resolved")]
    count = {}
    for t in asked:
        count[t["category"]] = count.get(t["category"], 0) + 1
    yes = sum(v["helpful"] for v in votes)
    return {"conversations": len(chats), "questions": len(turns), "categories": count,
            "helpful": yes, "not_helpful": len(votes) - yes,
            "helpful_pct": round(100 * yes / len(votes)) if votes else None,
            "unanswered": [t for t in turns if t["kind"] == "unsure"],
            "errors": sum(t["kind"] == "error" for t in turns),
            "handoffs": sum(t["kind"] == "escalate" for t in turns),
            "tickets": len(tickets),
            "escalation_pct": (round(100 * len(chats & {t["conversation"] for t in tickets}) / len(chats))
                               if chats else None)}
