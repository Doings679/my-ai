import sqlite3
import json
from datetime import datetime
from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS threads (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                persona TEXT DEFAULT 'general',
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT NOT NULL,
                role TEXT NOT NULL,
                parts_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (thread_id) REFERENCES threads(id) ON DELETE CASCADE
            )
        """)
        conn.commit()


def list_threads():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, persona, updated_at FROM threads ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_thread_history(thread_id):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT role, parts_json FROM messages WHERE thread_id = ? ORDER BY id ASC",
            (thread_id,)
        ).fetchall()
        return [{"role": r["role"], "parts": json.loads(r["parts_json"])} for r in rows]


def save_message(thread_id, title, persona, role, parts):
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        existing = conn.execute("SELECT id FROM threads WHERE id = ?", (thread_id,)).fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO threads (id, title, persona, updated_at) VALUES (?, ?, ?, ?)",
                (thread_id, title, persona, now)
            )
        else:
            conn.execute(
                "UPDATE threads SET updated_at = ?, persona = ? WHERE id = ?",
                (now, persona, thread_id)
            )
        conn.execute(
            "INSERT INTO messages (thread_id, role, parts_json, created_at) VALUES (?, ?, ?, ?)",
            (thread_id, role, json.dumps(parts), now)
        )
        conn.commit()


def delete_thread(thread_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM messages WHERE thread_id = ?", (thread_id,))
        conn.execute("DELETE FROM threads WHERE id = ?", (thread_id,))
        conn.commit()
