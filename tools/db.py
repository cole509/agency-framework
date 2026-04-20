# tools/db.py
"""
SQLite conversation state for the iMessage Bridge bots.

Stores conversations, message history, and follow-up schedules.
Message history is what gets passed to Claude API as the messages array.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

DEFAULT_DB_PATH = str(Path(__file__).resolve().parent.parent / ".tmp" / "bridge.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    contact_id TEXT PRIMARY KEY,
    phone TEXT NOT NULL,
    bot_type TEXT NOT NULL CHECK (bot_type IN ('setter', 'lns')),
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'paused_human', 'completed', 'expired', 'cancelled')),
    salesperson TEXT NOT NULL,
    started_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    follow_up_count INTEGER NOT NULL DEFAULT 0,
    nurture_step TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contact_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('lead', 'bot', 'human_rep')),
    body TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    FOREIGN KEY (contact_id) REFERENCES conversations(contact_id)
);

CREATE TABLE IF NOT EXISTS follow_ups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contact_id TEXT NOT NULL,
    scheduled_at TEXT NOT NULL,
    attempt_number INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'sent', 'cancelled')),
    FOREIGN KEY (contact_id) REFERENCES conversations(contact_id)
);
"""


class ConversationDB:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def execute(self, sql: str, params=()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    # -- Conversations --

    def create_conversation(self, contact_id: str, phone: str, bot_type: str, salesperson: str):
        now = datetime.now(timezone.utc).isoformat()
        # Clean up orphaned messages/follow-ups from any previous conversation
        self.conn.execute("DELETE FROM messages WHERE contact_id = ?", (contact_id,))
        self.conn.execute("DELETE FROM follow_ups WHERE contact_id = ?", (contact_id,))
        self.conn.execute(
            """INSERT OR REPLACE INTO conversations
               (contact_id, phone, bot_type, status, salesperson, started_at, updated_at, follow_up_count, nurture_step)
               VALUES (?, ?, ?, 'active', ?, ?, ?, 0, NULL)""",
            (contact_id, phone, bot_type, salesperson, now, now),
        )
        self.conn.commit()

    def get_conversation(self, contact_id: str) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT * FROM conversations WHERE contact_id = ?", (contact_id,)
        ).fetchone()
        return dict(row) if row else None

    def update_conversation(self, contact_id: str, **fields):
        allowed = {"status", "follow_up_count", "nurture_step", "bot_type"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [contact_id]
        self.conn.execute(
            f"UPDATE conversations SET {set_clause} WHERE contact_id = ?", values
        )
        self.conn.commit()

    def get_conversation_summary(self, contact_id: str) -> Optional[str]:
        """Build a summary of previous conversation for returning patients.

        Returns None if no meaningful conversation history exists.
        """
        conv = self.get_conversation(contact_id)
        if not conv:
            return None

        messages = self.get_messages(contact_id)
        # Filter out system messages to get real exchanges
        real_messages = [m for m in messages if not m["body"].startswith("[System:")]
        if not real_messages:
            return None

        # Build a brief summary
        bot_messages = [m["body"] for m in real_messages if m["role"] == "bot"]
        lead_messages = [m["body"] for m in real_messages if m["role"] == "lead"]

        summary_parts = []
        summary_parts.append(f"Previous conversation status: {conv['status']}")
        if conv.get("nurture_step"):
            summary_parts.append(f"Nurture progress: {conv['nurture_step']}")
        summary_parts.append(f"Last activity: {conv['updated_at']}")
        summary_parts.append(f"Messages exchanged: {len(real_messages)}")

        if lead_messages:
            summary_parts.append("What the patient said:")
            for msg in lead_messages[-5:]:  # Last 5 lead messages
                summary_parts.append(f"  - \"{msg}\"")

        return "\n".join(summary_parts)

    # -- Messages --

    def add_message(self, contact_id: str, role: str, body: str):
        now = datetime.now(timezone.utc).isoformat()
        self.conn.execute(
            "INSERT INTO messages (contact_id, role, body, timestamp) VALUES (?, ?, ?, ?)",
            (contact_id, role, body, now),
        )
        self.conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE contact_id = ?",
            (now, contact_id),
        )
        self.conn.commit()

    def get_messages(self, contact_id: str) -> list:
        rows = self.conn.execute(
            "SELECT * FROM messages WHERE contact_id = ? ORDER BY id ASC",
            (contact_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_messages_as_claude_format(self, contact_id: str) -> list:
        """Convert message history to Claude API messages format.

        lead -> user, bot/human_rep -> assistant.
        """
        messages = self.get_messages(contact_id)
        result = []
        for m in messages:
            role = "user" if m["role"] == "lead" else "assistant"
            result.append({"role": role, "content": m["body"]})
        return result

    # -- Follow-ups --

    def schedule_follow_up(self, contact_id: str, scheduled_at: str, attempt_number: int):
        self.conn.execute(
            "INSERT INTO follow_ups (contact_id, scheduled_at, attempt_number, status) VALUES (?, ?, ?, 'pending')",
            (contact_id, scheduled_at, attempt_number),
        )
        self.conn.commit()

    def get_pending_follow_ups(self, as_of: str) -> list:
        rows = self.conn.execute(
            "SELECT * FROM follow_ups WHERE status = 'pending' AND scheduled_at <= ? ORDER BY scheduled_at ASC",
            (as_of,),
        ).fetchall()
        return [dict(r) for r in rows]

    def mark_follow_up_sent(self, follow_up_id: int):
        self.conn.execute(
            "UPDATE follow_ups SET status = 'sent' WHERE id = ?", (follow_up_id,)
        )
        self.conn.commit()

    def cancel_follow_ups(self, contact_id: str):
        self.conn.execute(
            "UPDATE follow_ups SET status = 'cancelled' WHERE contact_id = ? AND status = 'pending'",
            (contact_id,),
        )
        self.conn.commit()
