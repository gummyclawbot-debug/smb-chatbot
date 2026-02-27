"""
Flask backend — REST API + Admin panel for SMB Chatbot.
"""

import os
import functools
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash
from flask_cors import CORS

from chatbot.engine import ChatbotEngine
from chatbot.notifications import notify_new_conversation, notify_booking

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
TRAINING_DIR = BASE_DIR / "training_data"

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key-change-me")
CORS(app)

engine = ChatbotEngine(str(TRAINING_DIR))

# ---------------------------------------------------------------------------
# Auth helper
# ---------------------------------------------------------------------------

def admin_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated

# ---------------------------------------------------------------------------
# Chat API
# ---------------------------------------------------------------------------

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    user_text = data.get("message", "").strip()
    session_id = data.get("session_id")

    if not user_text:
        return jsonify({"error": "Empty message"}), 400

    # Check if this is a booking command: "book <slot_id> <name>"
    if user_text.lower().startswith("book "):
        parts = user_text.split(maxsplit=2)
        if len(parts) >= 3 and parts[1].isdigit():
            slot = engine.bookings.book(int(parts[1]), parts[2])
            if slot:
                notify_booking(slot)
                reply = f"✅ Booked! Slot #{slot['id']} on {slot['date']} at {slot['time']} for {parts[2]}."
            else:
                reply = "Sorry, that slot is no longer available."
            s = engine.sessions.get_or_create(session_id)
            s.add_message("user", user_text)
            s.add_message("bot", reply)
            return jsonify({"session_id": s.id, "reply": reply})

    result = engine.respond(user_text, session_id)

    # Notify on first message of a session
    s = engine.sessions.get(result["session_id"])
    if s and len(s.history) <= 2:
        notify_new_conversation(result["session_id"], user_text)

    return jsonify(result)


@app.route("/api/slots", methods=["GET"])
def slots():
    date = request.args.get("date")
    return jsonify(engine.bookings.available_slots(date))


@app.route("/api/config", methods=["GET"])
def widget_config():
    return jsonify({
        "business_name": os.environ.get("BUSINESS_NAME", "Our Business"),
        "primary_color": os.environ.get("WIDGET_PRIMARY_COLOR", "#2563eb"),
        "header_text": os.environ.get("WIDGET_HEADER_TEXT", "Chat with us!"),
        "placeholder": os.environ.get("WIDGET_PLACEHOLDER", "Type your message..."),
        "position": os.environ.get("WIDGET_POSITION", "bottom-right"),
    })

# ---------------------------------------------------------------------------
# Chat widget page
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("widget.html")

@app.route("/embed.js")
def embed_js():
    return app.send_static_file("js/embed.js"), 200, {"Content-Type": "application/javascript"}

# ---------------------------------------------------------------------------
# Admin panel
# ---------------------------------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == os.environ.get("ADMIN_USERNAME", "admin") and password == os.environ.get("ADMIN_PASSWORD", "changeme"):
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Invalid credentials", "error")
    return render_template("login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    sessions = engine.sessions.all_sessions()
    sessions.sort(key=lambda s: s.last_active, reverse=True)
    bookings = [s for s in engine.bookings.slots if not s["available"]]
    return render_template("admin.html", sessions=sessions, bookings=bookings, business=engine.store.business_info)


@app.route("/admin/faq", methods=["GET", "POST"])
@admin_required
def admin_faq():
    if request.method == "POST":
        question = request.form.get("question", "").strip()
        answer = request.form.get("answer", "").strip()
        if question and answer:
            engine.store.faq.append({"question": question, "answer": answer})
            flash("FAQ added!", "success")
        return redirect(url_for("admin_faq"))
    return render_template("faq.html", faqs=engine.store.faq)


@app.route("/admin/faq/delete/<int:idx>", methods=["POST"])
@admin_required
def admin_faq_delete(idx):
    if 0 <= idx < len(engine.store.faq):
        engine.store.faq.pop(idx)
        flash("FAQ deleted", "success")
    return redirect(url_for("admin_faq"))


@app.route("/admin/slots", methods=["GET", "POST"])
@admin_required
def admin_slots():
    if request.method == "POST":
        date = request.form.get("date")
        time = request.form.get("time")
        if date and time:
            engine.bookings.add_slot(date, time)
            flash("Slot added!", "success")
        return redirect(url_for("admin_slots"))
    return render_template("slots.html", slots=engine.bookings.slots)


@app.route("/admin/slots/cancel/<int:slot_id>", methods=["POST"])
@admin_required
def admin_slot_cancel(slot_id):
    engine.bookings.cancel(slot_id)
    flash("Booking cancelled", "success")
    return redirect(url_for("admin_slots"))


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

def main():
    port = int(os.environ.get("FLASK_PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    print(f"🤖 SMB Chatbot running on http://localhost:{port}")
    print(f"📋 Admin panel: http://localhost:{port}/admin")
    app.run(host="0.0.0.0", port=port, debug=debug)


if __name__ == "__main__":
    main()
