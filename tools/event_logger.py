"""
Event logger for agent activity tracking.

Writes append-only JSONL files to data/events/ (one file per day).
Used by agents, triggers, and the command center dashboard.
"""

import json
import os
from datetime import datetime, timezone


DEFAULT_EVENTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "events",
)


def log_event(
    agent_id: str,
    event_type: str,
    client_id: str | None,
    details: dict,
    events_dir: str = DEFAULT_EVENTS_DIR,
) -> None:
    """Append an event to today's JSONL file."""
    os.makedirs(events_dir, exist_ok=True)
    now = datetime.now(timezone.utc)
    filename = now.strftime("%Y-%m-%d") + ".jsonl"
    filepath = os.path.join(events_dir, filename)

    event = {
        "timestamp": now.isoformat(),
        "agentId": agent_id,
        "eventType": event_type,
        "clientId": client_id,
        "details": details,
    }

    with open(filepath, "a") as f:
        f.write(json.dumps(event) + "\n")


def read_events(date: str, events_dir: str = DEFAULT_EVENTS_DIR) -> list[dict]:
    """Read all events from a specific date's JSONL file."""
    filepath = os.path.join(events_dir, f"{date}.jsonl")
    if not os.path.exists(filepath):
        return []

    events = []
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events
