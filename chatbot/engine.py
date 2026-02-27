"""
SMB Chatbot Engine — lightweight intent-based NLP chatbot.
Uses spaCy for NLP + rapidfuzz for fuzzy matching against trained intents.
Fully offline-capable once the spaCy model is downloaded.
"""

import json
import os
import re
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from rapidfuzz import fuzz, process

# ---------------------------------------------------------------------------
# Intent / response store
# ---------------------------------------------------------------------------

class IntentStore:
    """Stores intents, patterns, and responses loaded from JSON training data."""

    def __init__(self):
        self.intents: list = []
        self.faq: list = []
        self.business_info: dict = {}

    def load_training_file(self, path: str):
        with open(path, "r") as f:
            data = json.load(f)
        if "intents" in data:
            self.intents.extend(data["intents"])
        if "faq" in data:
            self.faq.extend(data["faq"])
        if "business" in data:
            self.business_info.update(data["business"])

    def load_directory(self, directory: str):
        d = Path(directory)
        if not d.exists():
            return
        for p in sorted(d.glob("*.json")):
            self.load_training_file(str(p))

    def all_patterns(self) -> list:
        """Return (pattern, intent_tag, response) triples."""
        results = []
        for intent in self.intents:
            tag = intent.get("tag", "")
            responses = intent.get("responses", [])
            resp = responses[0] if responses else ""
            for pattern in intent.get("patterns", []):
                results.append((pattern.lower(), tag, resp))
        for item in self.faq:
            q = item.get("question", "")
            a = item.get("answer", "")
            results.append((q.lower(), "faq", a))
        return results


# ---------------------------------------------------------------------------
# Session memory
# ---------------------------------------------------------------------------

class Session:
    def __init__(self, session_id: Optional[str] = None):
        self.id = session_id or str(uuid.uuid4())
        self.created = datetime.utcnow()
        self.last_active = self.created
        self.context: dict = {}
        self.history: list = []

    def add_message(self, role: str, text: str):
        self.last_active = datetime.utcnow()
        self.history.append({
            "role": role,
            "text": text,
            "timestamp": self.last_active.isoformat(),
        })

    def to_dict(self):
        return {
            "id": self.id,
            "created": self.created.isoformat(),
            "last_active": self.last_active.isoformat(),
            "context": self.context,
            "history": self.history,
        }


class SessionStore:
    def __init__(self, ttl_minutes: int = 60):
        self._sessions: dict = {}
        self.ttl = timedelta(minutes=ttl_minutes)

    def get_or_create(self, session_id: Optional[str] = None) -> Session:
        self._cleanup()
        if session_id and session_id in self._sessions:
            return self._sessions[session_id]
        s = Session(session_id)
        self._sessions[s.id] = s
        return s

    def get(self, session_id: str) -> Optional[Session]:
        return self._sessions.get(session_id)

    def all_sessions(self) -> list:
        self._cleanup()
        return list(self._sessions.values())

    def _cleanup(self):
        now = datetime.utcnow()
        expired = [k for k, v in self._sessions.items() if now - v.last_active > self.ttl]
        for k in expired:
            del self._sessions[k]


# ---------------------------------------------------------------------------
# Booking manager
# ---------------------------------------------------------------------------

class BookingManager:
    def __init__(self):
        self.slots: list = []  # {id, date, time, duration, available, booked_by}
        self._load_default_slots()

    def _load_default_slots(self):
        """Generate sample slots for the next 7 days."""
        today = datetime.utcnow().date()
        slot_id = 1
        for d in range(7):
            date = today + timedelta(days=d)
            if date.weekday() >= 6:  # skip Sunday
                continue
            for hour in [9, 10, 11, 13, 14, 15, 16]:
                self.slots.append({
                    "id": slot_id,
                    "date": date.isoformat(),
                    "time": f"{hour:02d}:00",
                    "duration": 60,
                    "available": True,
                    "booked_by": None,
                })
                slot_id += 1

    def available_slots(self, date: Optional[str] = None) -> list:
        slots = [s for s in self.slots if s["available"]]
        if date:
            slots = [s for s in slots if s["date"] == date]
        return slots[:10]

    def book(self, slot_id: int, name: str, contact: str = "") -> Optional[dict]:
        for s in self.slots:
            if s["id"] == slot_id and s["available"]:
                s["available"] = False
                s["booked_by"] = {"name": name, "contact": contact, "booked_at": datetime.utcnow().isoformat()}
                return s
        return None

    def cancel(self, slot_id: int) -> bool:
        for s in self.slots:
            if s["id"] == slot_id and not s["available"]:
                s["available"] = True
                s["booked_by"] = None
                return True
        return False

    def add_slot(self, date: str, time: str, duration: int = 60) -> dict:
        new_id = max((s["id"] for s in self.slots), default=0) + 1
        slot = {"id": new_id, "date": date, "time": time, "duration": duration, "available": True, "booked_by": None}
        self.slots.append(slot)
        return slot


# ---------------------------------------------------------------------------
# Chatbot Engine
# ---------------------------------------------------------------------------

class ChatbotEngine:
    FUZZY_THRESHOLD = 65

    def __init__(self, training_dir: Optional[str] = None):
        self.store = IntentStore()
        self.sessions = SessionStore()
        self.bookings = BookingManager()
        if training_dir:
            self.store.load_directory(training_dir)

    def load_training(self, path: str):
        if os.path.isdir(path):
            self.store.load_directory(path)
        else:
            self.store.load_training_file(path)

    def respond(self, user_text: str, session_id: Optional[str] = None) -> dict:
        session = self.sessions.get_or_create(session_id)
        session.add_message("user", user_text)

        text_lower = user_text.lower().strip()

        # Check for booking intent keywords
        if any(kw in text_lower for kw in ["book", "appointment", "schedule", "reserve"]):
            reply = self._handle_booking_query(text_lower, session)
        elif any(kw in text_lower for kw in ["cancel", "cancel appointment"]):
            reply = "To cancel a booking, please provide your booking ID or call us directly."
        elif any(kw in text_lower for kw in ["hour", "open", "close", "when"]):
            reply = self._lookup_business_field("hours", "hours")
        elif any(kw in text_lower for kw in ["address", "location", "where", "directions"]):
            reply = self._lookup_business_field("address", "location")
        elif any(kw in text_lower for kw in ["phone", "call", "number"]):
            reply = self._lookup_business_field("phone", "phone number")
        elif any(kw in text_lower for kw in ["email", "mail"]):
            reply = self._lookup_business_field("email", "email")
        else:
            reply = self._fuzzy_match(text_lower)

        session.add_message("bot", reply)
        return {
            "session_id": session.id,
            "reply": reply,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _lookup_business_field(self, field: str, label: str) -> str:
        val = self.store.business_info.get(field) or os.environ.get(f"BUSINESS_{field.upper()}", "")
        if val:
            return f"Our {label}: {val}"
        return f"Sorry, I don't have our {label} on file. Please contact us directly!"

    def _handle_booking_query(self, text: str, session: Session) -> str:
        slots = self.bookings.available_slots()
        if not slots:
            return "Sorry, we don't have any available slots right now. Please call us to arrange an appointment."
        slot_lines = [f"  • Slot #{s['id']}: {s['date']} at {s['time']}" for s in slots[:5]]
        return (
            "Here are our next available appointment slots:\n"
            + "\n".join(slot_lines)
            + "\n\nTo book, reply with: book <slot #> <your name>"
        )

    def _fuzzy_match(self, text: str) -> str:
        patterns = self.store.all_patterns()
        if not patterns:
            return self._default_reply()

        choices = [p[0] for p in patterns]
        result = process.extractOne(text, choices, scorer=fuzz.token_sort_ratio)
        if result and result[1] >= self.FUZZY_THRESHOLD:
            idx = choices.index(result[0])
            tag = patterns[idx][1]
            resp = patterns[idx][2]
            # Substitute business info placeholders
            resp = self._substitute_placeholders(resp)
            return resp

        return self._default_reply()

    def _substitute_placeholders(self, text: str) -> str:
        info = self.store.business_info
        replacements = {
            "{business_name}": info.get("name", os.environ.get("BUSINESS_NAME", "our business")),
            "{phone}": info.get("phone", os.environ.get("BUSINESS_PHONE", "")),
            "{email}": info.get("email", os.environ.get("BUSINESS_EMAIL", "")),
            "{address}": info.get("address", os.environ.get("BUSINESS_ADDRESS", "")),
            "{hours}": info.get("hours", os.environ.get("BUSINESS_HOURS", "")),
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        return text

    def _default_reply(self) -> str:
        return (
            "I'm not sure I understand. Could you rephrase that?\n"
            "You can ask me about:\n"
            "  • Our services and pricing\n"
            "  • Business hours and location\n"
            "  • Booking an appointment\n"
            "  • Frequently asked questions"
        )
