# tools/ghl_v2.py
"""
GHL v2 API client using Private Integration Token (PIT).

Covers: contacts, appointments, calendars, tags, custom fields,
conversation message logging. Used by the bot engine for all GHL operations.

The existing tools/ghl.py uses the v1 API and is kept for backward
compatibility with the bridge's contact lookup. This client is for
all new v2 operations the bots need.
"""

import os
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://services.leadconnectorhq.com"


class GHLClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        location_id: Optional[str] = None,
    ):
        self.api_key = api_key or os.getenv("GHL_PRIVATE_INTEGRATION_KEY", "")
        self.location_id = location_id or os.getenv("GHL_LOCATION_ID", "")
        self.http = httpx.Client(base_url=BASE_URL, timeout=30)

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Version": "2021-07-28",
        }

    # -- Contacts --

    def get_contact(self, contact_id: str) -> dict:
        r = self.http.get(f"/contacts/{contact_id}", headers=self._headers())
        r.raise_for_status()
        return r.json().get("contact", r.json())

    def update_contact(self, contact_id: str, **fields) -> dict:
        r = self.http.put(
            f"/contacts/{contact_id}",
            headers=self._headers(),
            json=fields,
        )
        r.raise_for_status()
        return r.json()

    def add_tags(self, contact_id: str, tags: list[str]) -> dict:
        r = self.http.post(
            f"/contacts/{contact_id}/tags",
            headers=self._headers(),
            json={"tags": tags},
        )
        r.raise_for_status()
        return r.json()

    def remove_tags(self, contact_id: str, tags: list[str]) -> dict:
        r = self.http.delete(
            f"/contacts/{contact_id}/tags",
            headers=self._headers(),
            json={"tags": tags},
        )
        r.raise_for_status()
        return r.json()

    # -- Appointments --

    def get_contact_appointments(self, contact_id: str) -> list[dict]:
        r = self.http.get(
            f"/contacts/{contact_id}/appointments",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json().get("events", [])

    def has_upcoming_appointment(self, contact_id: str) -> bool:
        """Check if contact has an appointment that hasn't passed yet.

        Uses a 24-hour buffer -- an appointment is considered "upcoming"
        until 24 hours after its start time.

        GHL API uses "appointmentStatus" (not "status") for the appointment state.
        GHL returns startTime as "2026-04-19 18:30:00" (space separator, no TZ).
        """
        appointments = self.get_contact_appointments(contact_id)
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

        for apt in appointments:
            status = apt.get("appointmentStatus", apt.get("status", ""))
            if status not in ("confirmed", "new"):
                continue

            start_str = apt.get("startTime", "")
            if not start_str:
                continue

            try:
                # Handle both "2026-04-19 18:30:00" and "2026-04-19T18:30:00Z" formats
                start_str = start_str.replace("T", " ").replace("Z", "")
                start_dt = datetime.strptime(start_str[:19], "%Y-%m-%d %H:%M:%S")
                start_dt = start_dt.replace(tzinfo=timezone.utc)
                if start_dt > cutoff:
                    return True
            except (ValueError, TypeError):
                continue

        return False

    def get_free_slots(self, calendar_id: str, start_date: str, end_date: str) -> dict:
        r = self.http.get(
            f"/calendars/{calendar_id}/free-slots",
            headers=self._headers(),
            params={
                "startDate": start_date,
                "endDate": end_date,
            },
        )
        r.raise_for_status()
        return r.json().get("slots", r.json())

    def book_appointment(
        self,
        calendar_id: str,
        contact_id: str,
        start_time: str,
        title: str = "Discovery Call",
    ) -> dict:
        r = self.http.post(
            "/calendars/events/appointments",
            headers=self._headers(),
            json={
                "calendarId": calendar_id,
                "contactId": contact_id,
                "startTime": start_time,
                "title": title,
                "locationId": self.location_id,
            },
        )
        r.raise_for_status()
        return r.json()

    def cancel_appointment(self, appointment_id: str) -> dict:
        r = self.http.put(
            f"/calendars/events/appointments/{appointment_id}",
            headers=self._headers(),
            json={"status": "cancelled"},
        )
        r.raise_for_status()
        return r.json()

    def reschedule_appointment(
        self, appointment_id: str, start_time: str
    ) -> dict:
        r = self.http.put(
            f"/calendars/events/appointments/{appointment_id}",
            headers=self._headers(),
            json={"startTime": start_time},
        )
        r.raise_for_status()
        return r.json()

    # -- Conversation Logging --

    def _get_or_create_conversation(self, contact_id: str) -> str:
        """Find existing conversation for a contact, or create one."""
        r = self.http.get(
            "/conversations/search",
            headers=self._headers(),
            params={"locationId": self.location_id, "contactId": contact_id},
        )
        r.raise_for_status()
        convs = r.json().get("conversations", [])
        if convs:
            return convs[0]["id"]
        # Create new conversation
        r = self.http.post(
            "/conversations",
            headers=self._headers(),
            json={"locationId": self.location_id, "contactId": contact_id},
        )
        r.raise_for_status()
        return r.json().get("conversation", {}).get("id", "")

    def log_conversation_message(
        self,
        contact_id: str,
        body: str,
        direction: str = "outbound",
    ) -> dict:
        conversation_id = self._get_or_create_conversation(contact_id)
        r = self.http.post(
            "/conversations/messages",
            headers=self._headers(),
            json={
                "type": "SMS",
                "contactId": contact_id,
                "conversationId": conversation_id,
                "message": body,
            },
        )
        r.raise_for_status()
        return r.json()
