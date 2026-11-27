"""Two kinds of memory, deliberately separate:
- short-term: the message history of one session (replayed to the model each turn)
- long-term: durable user preferences, injected into the system prompt in *every* session
"""
from __future__ import annotations

import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT);
CREATE TABLE IF NOT EXISTS prefs(user_id TEXT, key TEXT, value TEXT, PRIMARY KEY(user_id, key));
"""


class Memory:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)

    def append(self, session_id: str, role: str, content) -> None:
        self.db.execute("INSERT INTO messages(session_id, role, content) VALUES (?,?,?)",
                        (session_id, role, json.dumps(content)))
        self.db.commit()

    def history(self, session_id: str) -> list[dict]:
        rows = self.db.execute("SELECT role, content FROM messages WHERE session_id=? ORDER BY id", (session_id,))
        return [{"role": r, "content": json.loads(c)} for r, c in rows]

    def set_pref(self, user_id: str, key: str, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO prefs VALUES (?,?,?)", (user_id, key, value))
        self.db.commit()

    def prefs(self, user_id: str) -> dict[str, str]:
        return dict(self.db.execute("SELECT key, value FROM prefs WHERE user_id=?", (user_id,)))
