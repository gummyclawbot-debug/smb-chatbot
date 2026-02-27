"""Basic tests for the chatbot engine."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chatbot.engine import ChatbotEngine

ROOT = os.path.join(os.path.dirname(__file__), "..")
TRAINING = os.path.join(ROOT, "training_data")


def test_greeting():
    engine = ChatbotEngine(TRAINING)
    result = engine.respond("hello")
    assert result["reply"]
    assert result["session_id"]


def test_menu_query():
    engine = ChatbotEngine(TRAINING)
    result = engine.respond("what's on the menu?")
    assert "menu" in result["reply"].lower() or "coffee" in result["reply"].lower() or "serve" in result["reply"].lower()


def test_booking_slots():
    engine = ChatbotEngine(TRAINING)
    result = engine.respond("I want to book an appointment")
    assert "slot" in result["reply"].lower() or "appointment" in result["reply"].lower()


def test_session_persistence():
    engine = ChatbotEngine(TRAINING)
    r1 = engine.respond("hi")
    sid = r1["session_id"]
    r2 = engine.respond("thanks", session_id=sid)
    assert r2["session_id"] == sid
    session = engine.sessions.get(sid)
    assert len(session.history) == 4  # 2 user + 2 bot


def test_booking_manager():
    engine = ChatbotEngine(TRAINING)
    slots = engine.bookings.available_slots()
    assert len(slots) > 0
    slot = slots[0]
    result = engine.bookings.book(slot["id"], "Test User", "test@test.com")
    assert result is not None
    assert not result["available"]


def test_default_reply():
    engine = ChatbotEngine(TRAINING)
    result = engine.respond("asdflkjasdf random gibberish xyz123")
    assert "not sure" in result["reply"].lower() or "rephrase" in result["reply"].lower()


if __name__ == "__main__":
    for name, func in list(globals().items()):
        if name.startswith("test_") and callable(func):
            try:
                func()
                print(f"✅ {name}")
            except Exception as e:
                print(f"❌ {name}: {e}")
