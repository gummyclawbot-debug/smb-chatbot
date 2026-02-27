"""
Notification hooks — email (SMTP), SMS (Twilio), and webhooks.
"""

import json
import logging
import os
import smtplib
from email.mime.text import MIMEText

import requests

logger = logging.getLogger(__name__)


def send_email(subject: str, body: str, to: Optional[str] = None) -> bool:
    host = os.environ.get("SMTP_HOST")
    port = int(os.environ.get("SMTP_PORT", 587))
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASSWORD")
    from_addr = os.environ.get("SMTP_FROM", user)
    to_addr = to or os.environ.get("NOTIFICATION_EMAIL")

    if not all([host, user, password, to_addr]):
        logger.warning("Email not configured — skipping notification")
        return False

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr

    try:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        logger.info(f"Email sent to {to_addr}")
        return True
    except Exception as e:
        logger.error(f"Email failed: {e}")
        return False


def send_sms(body: str, to: Optional[str] = None) -> bool:
    sid = os.environ.get("TWILIO_ACCOUNT_SID")
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_number = os.environ.get("TWILIO_PHONE_NUMBER")
    to_number = to or os.environ.get("NOTIFICATION_PHONE")

    if not all([sid, token, from_number, to_number]):
        logger.warning("Twilio not configured — skipping SMS")
        return False

    try:
        resp = requests.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
            data={"Body": body, "From": from_number, "To": to_number},
            auth=(sid, token),
            timeout=10,
        )
        resp.raise_for_status()
        logger.info(f"SMS sent to {to_number}")
        return True
    except Exception as e:
        logger.error(f"SMS failed: {e}")
        return False


def send_webhook(event: str, data: dict) -> bool:
    url = os.environ.get("WEBHOOK_URL")
    secret = os.environ.get("WEBHOOK_SECRET", "")

    if not url:
        return False

    payload = {"event": event, "data": data}
    headers = {"Content-Type": "application/json"}
    if secret:
        headers["X-Webhook-Secret"] = secret

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Webhook failed: {e}")
        return False


def notify_new_conversation(session_id: str, first_message: str):
    """Notify business owner of a new customer conversation."""
    subject = "New Customer Chat"
    body = f"A new customer started chatting.\n\nSession: {session_id}\nFirst message: {first_message}"
    send_email(subject, body)
    send_sms(f"New chat from customer: {first_message[:100]}")
    send_webhook("new_conversation", {"session_id": session_id, "message": first_message})


def notify_booking(slot: dict):
    """Notify business owner of a new booking."""
    subject = f"New Booking — {slot['date']} at {slot['time']}"
    body = f"Booking confirmed:\nDate: {slot['date']}\nTime: {slot['time']}\nCustomer: {slot.get('booked_by', {}).get('name', 'Unknown')}"
    send_email(subject, body)
    send_sms(f"New booking: {slot['date']} {slot['time']}")
    send_webhook("new_booking", slot)
