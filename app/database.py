"""SQLite database: meetings and transcript segments."""
import sqlite3
from datetime import datetime
from app.config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""CREATE TABLE IF NOT EXISTS meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL,
        ended INTEGER DEFAULT 0,
        summary TEXT DEFAULT '',
        decisions TEXT DEFAULT '',
        actions TEXT DEFAULT '',
        email TEXT DEFAULT ''
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS segments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        meeting_id INTEGER NOT NULL,
        start_sec REAL NOT NULL,
        text TEXT NOT NULL
    )""")
    conn.commit()
    conn.close()


def create_meeting(title):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO meetings (title, created_at) VALUES (?, ?)",
        (title, datetime.now().strftime("%Y-%m-%d %H:%M")),
    )
    conn.commit()
    meeting_id = cur.lastrowid
    conn.close()
    return meeting_id


def add_segment(meeting_id, start_sec, text):
    conn = get_conn()
    conn.execute(
        "INSERT INTO segments (meeting_id, start_sec, text) VALUES (?, ?, ?)",
        (meeting_id, start_sec, text),
    )
    conn.commit()
    conn.close()


def get_segments(meeting_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT start_sec, text FROM segments WHERE meeting_id = ? ORDER BY start_sec",
        (meeting_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_meeting(meeting_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    meeting = dict(row)
    meeting["segments"] = get_segments(meeting_id)
    return meeting


def list_meetings(query=""):
    conn = get_conn()
    if query:
        like = "%" + query + "%"
        rows = conn.execute(
            """SELECT * FROM meetings WHERE title LIKE ? OR id IN
               (SELECT meeting_id FROM segments WHERE text LIKE ?)
               ORDER BY id DESC""",
            (like, like),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM meetings ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_notes(meeting_id, summary, decisions, actions, email=None, ended=None):
    conn = get_conn()
    conn.execute(
        "UPDATE meetings SET summary = ?, decisions = ?, actions = ? WHERE id = ?",
        (summary, decisions, actions, meeting_id),
    )
    if email is not None:
        conn.execute("UPDATE meetings SET email = ? WHERE id = ?", (email, meeting_id))
    if ended is not None:
        conn.execute("UPDATE meetings SET ended = ? WHERE id = ?", (ended, meeting_id))
    conn.commit()
    conn.close()
