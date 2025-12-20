import sqlite3
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

import os  # Add this import

# --- OLD ---
# DB_PATH = "mcp_chat.db"

# --- NEW ---
# Ensure the data directory exists
DATA_DIR = os.path.join(os.getcwd(), "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Save the DB inside that directory
DB_PATH = os.path.join(DATA_DIR, "mcp_chat.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database tables."""
    conn = get_db_connection()
    c = conn.cursor()

    # 1. Sessions Table
    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            title TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 2. Messages Table
    # Stores role (user/assistant), content, and the complex tool_calls JSON
    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            role TEXT,
            content TEXT,
            tool_calls TEXT, -- JSON string
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)

    conn.commit()
    conn.close()


# --- Session Management ---


def create_session(title: Optional[str] = None) -> str:
    session_id = str(uuid.uuid4())
    if not title:
        title = f"New Chat {session_id[:8]}"

    conn = get_db_connection()
    conn.execute("INSERT INTO sessions (id, title) VALUES (?, ?)", (session_id, title))
    conn.commit()
    conn.close()
    return session_id


def list_sessions() -> List[Dict]:
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM sessions ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_session(session_id: str) -> Optional[Dict]:
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_session(session_id: str):
    conn = get_db_connection()
    conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
    conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()


# --- Message Management ---


def save_message(
    session_id: str, role: str, content: str, tool_calls: Optional[List] = None
):
    conn = get_db_connection()
    tool_calls_json = json.dumps(tool_calls) if tool_calls else None

    conn.execute(
        "INSERT INTO messages (session_id, role, content, tool_calls) VALUES (?, ?, ?, ?)",
        (session_id, role, content, tool_calls_json),
    )
    conn.commit()
    conn.close()


def update_session_title(session_id: str, new_title: str):
    conn = get_db_connection()
    conn.execute("UPDATE sessions SET title = ? WHERE id = ?", (new_title, session_id))
    conn.commit()
    conn.close()


def get_messages(session_id: str) -> List[Dict]:
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,)
    ).fetchall()
    conn.close()

    results = []
    for row in rows:
        d = dict(row)
        # Parse JSON back to object
        if d["tool_calls"]:
            d["tool_calls"] = json.loads(d["tool_calls"])
        results.append(d)
    return results
