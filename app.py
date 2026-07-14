"""Smart Assistive Glove review prototype Flask application."""
from __future__ import annotations

import os
import random
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template, request

try:
    import requests
except ImportError:
    requests = None

try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=True)
except ImportError:
    pass

app = Flask(__name__)

GESTURES = {
    "Hello": "Hello!", "Thank You": "Thank you.", "Good Morning": "Good morning!",
    "Yes": "Yes.", "No": "No.", "Stop": "Please stop.",
    "Come Here": "Please come here.", "I Need Water": "I need water.",
    "I Need Food": "I need food.", "I Need Medicine": "I need medicine.",
    "I Need Bathroom": "I need to use the bathroom.",
    "Call My Parents": "Please call my parents immediately.",
    "Please Help Me": "Please help me.", "Emergency": "Emergency! Please help me immediately.",
}

GESTURE_POSES = {
    "Hello": {"thumb": 10, "index": 5, "middle": 5, "ring": 5, "little": 8},
    "Thank You": {"thumb": 20, "index": 18, "middle": 18, "ring": 18, "little": 20},
    "Good Morning": {"thumb": 15, "index": 8, "middle": 8, "ring": 8, "little": 10},
    "Yes": {"thumb": 5, "index": 96, "middle": 96, "ring": 96, "little": 96},
    "No": {"thumb": 20, "index": 15, "middle": 15, "ring": 90, "little": 90},
    "Stop": {"thumb": 8, "index": 4, "middle": 4, "ring": 4, "little": 6},
    "Come Here": {"thumb": 22, "index": 82, "middle": 18, "ring": 20, "little": 22},
    "I Need Water": {"thumb": 60, "index": 56, "middle": 20, "ring": 28, "little": 30},
    "I Need Food": {"thumb": 65, "index": 70, "middle": 75, "ring": 66, "little": 60},
    "I Need Medicine": {"thumb": 65, "index": 58, "middle": 60, "ring": 25, "little": 28},
    "I Need Bathroom": {"thumb": 76, "index": 75, "middle": 75, "ring": 75, "little": 75},
    "Call My Parents": {"thumb": 5, "index": 96, "middle": 96, "ring": 96, "little": 5},
    "Please Help Me": {"thumb": 72, "index": 66, "middle": 68, "ring": 70, "little": 70},
    "Emergency": {"thumb": 100, "index": 100, "middle": 100, "ring": 100, "little": 100},
}
ALERT_GESTURES = {"Emergency", "Please Help Me", "Call My Parents"}


def send_telegram_message(chat_id: str, message: str) -> dict:
    """Send one Telegram message and return a safe, UI-ready result."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if requests is None:
        return {"success": False, "error": "The requests package is not installed."}
    if not token:
        return {"success": False, "error": "TELEGRAM_BOT_TOKEN is not configured."}
    if not str(chat_id).strip():
        return {"success": False, "error": "Telegram Chat ID is required."}

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": str(chat_id).strip(), "text": message},
            timeout=10,
        )
        payload = response.json() if response.content else {}
        if response.ok and payload.get("ok"):
            return {"success": True}
        return {"success": False, "error": payload.get("description", "Telegram rejected the message.")}
    except requests.RequestException as exc:
        app.logger.warning("Telegram request failed: %s", type(exc).__name__)
        return {"success": False, "error": "Unable to reach Telegram. Check the network and Chat ID."}
    except ValueError:
        return {"success": False, "error": "Telegram returned an invalid response."}


def emergency_message(gesture: str, timestamp: str) -> str:
    return (
        "🚨 Smart Assistive Glove Alert\n\n"
        "Emergency Gesture Detected\n\n"
        f"Gesture:\n{gesture}\n\n"
        "User requires immediate assistance.\n\n"
        f"Time:\n{timestamp}\n\n"
        "Please contact immediately."
    )


def normalise_contacts(raw_contacts: object) -> list[dict]:
    """Accept only the safe contact fields sent from browser local storage."""
    if not isinstance(raw_contacts, list):
        return []
    contacts = []
    for contact in raw_contacts[:30]:
        if not isinstance(contact, dict):
            continue
        name = str(contact.get("name", "Contact")).strip()[:45] or "Contact"
        chat_id = str(contact.get("telegram_chat_id", contact.get("telegram", ""))).strip()[:50]
        contacts.append({"name": name, "telegram_chat_id": chat_id})
    return contacts


def deliver_to_contacts(contacts: list[dict], message: str) -> dict:
    results = []
    for contact in contacts:
        delivery = send_telegram_message(contact["telegram_chat_id"], message)
        results.append({
            "name": contact["name"],
            "status": "Delivered" if delivery["success"] else "Failed",
            **({"reason": delivery["error"]} if not delivery["success"] else {}),
        })
    return {
        "total_contacts": len(contacts),
        "success": sum(result["status"] == "Delivered" for result in results),
        "failed": sum(result["status"] == "Failed" for result in results),
        "results": results,
    }


@app.get("/")
def dashboard():
    return render_template("index.html")


@app.get("/api/glove-data")
def glove_data():
    return jsonify({
        "timestamp": datetime.now().strftime("%d %b %Y, %I:%M:%S %p"),
        "status": "Connected (Simulation)",
        "flex": {"thumb": random.randint(18, 92), "index": random.randint(15, 96), "middle": random.randint(15, 96), "ring": random.randint(15, 92), "little": random.randint(15, 88)},
        "accelerometer": {axis: round(random.uniform(-1.8, 1.8), 2) for axis in "xyz"},
    })


@app.post("/api/test-telegram")
def test_telegram():
    """Send a test message to one saved contact's own Telegram Chat ID."""
    contact = normalise_contacts([((request.get_json(silent=True) or {}).get("contact", {}))])
    if not contact:
        return jsonify({"ok": False, "message": "Contact details are required."}), 400
    result = deliver_to_contacts(contact, "✅ Test message from Smart Assistive Glove Prototype")
    return jsonify({"ok": True, "telegram": result})


@app.post("/api/simulate-gesture")
def simulate_gesture():
    data = request.get_json(silent=True) or {}
    gesture = data.get("gesture", "")
    if gesture not in GESTURES:
        return jsonify({"ok": False, "message": "Unknown gesture"}), 400

    timestamp = datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
    alert_required = gesture in ALERT_GESTURES
    telegram = ({"total_contacts": 0, "success": 0, "failed": 0, "results": []}
                if not alert_required else deliver_to_contacts(normalise_contacts(data.get("contacts")), emergency_message(gesture, timestamp)))
    return jsonify({"ok": True, "gesture": gesture, "sentence": GESTURES[gesture], "confidence": 98,
                    "glove_pose": GESTURE_POSES[gesture], "alert_required": alert_required,
                    "telegram": telegram, "timestamp": timestamp})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
