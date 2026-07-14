"""Smart Assistive Glove — Review 1 software prototype.

Hardware, ML classification and Telegram delivery are intentionally simulated.
"""
from __future__ import annotations

import random
import asyncio
import logging
import os
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template, request

try:
    from dotenv import load_dotenv
    # Load the project configuration explicitly.  ``override=True`` prevents an
    # empty variable inherited by the Flask process from masking a valid .env
    # value.
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=True)
except ImportError:
    pass

try:
    from telegram import Bot
except ImportError:
    Bot = None

app = Flask(__name__)

GESTURES = {
    "Hello": "Hello!",
    "Thank You": "Thank you.",
    "Good Morning": "Good morning!",
    "Yes": "Yes.",
    "No": "No.",
    "Stop": "Please stop.",
    "Come Here": "Please come here.",
    "I Need Water": "I need water.",
    "I Need Food": "I need food.",
    "I Need Medicine": "I need medicine.",
    "I Need Bathroom": "I need to use the bathroom.",
    "Call My Parents": "Please call my parents immediately.",
    "Please Help Me": "Please help me.",
    "Emergency": "Emergency! Please help me immediately.",
}

# Flex profiles are fixed per gesture so a selected gesture always has the same pose.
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

def send_telegram_alert(gesture: str, timestamp: str) -> dict:
    """Send a real Bot API message when credentials are configured."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if Bot is None:
        return {
            "sent": False,
            "mode": "missing_dependency",
            "message": "Telegram library is not installed. Run: pip install -r requirements.txt",
        }
    if not token or not chat_id:
        return {
            "sent": False,
            "mode": "not_configured",
            "message": "Telegram credentials are not configured.",
        }

    text = (
        "🚨 Smart Assistive Glove Alert\n\n"
        "Emergency Gesture Detected\n"
        f"Recognized Gesture: {gesture}\n\n"
        "User requires immediate assistance.\n"
        "Please contact immediately.\n\n"
        f"Time: {timestamp}"
    )

    async def deliver() -> None:
        async with Bot(token=token) as bot:
            await bot.send_message(chat_id=chat_id, text=text)

    try:
        asyncio.run(deliver())
        return {"sent": True, "mode": "live", "message": "Telegram message sent."}
    except Exception as exc:
        app.logger.warning("Telegram delivery failed: %s", type(exc).__name__)
        return {
            "sent": False,
            "mode": "failed",
            "message": "Telegram delivery failed. Ensure the bot has been started and the chat ID is correct.",
        }


@app.get("/")
def dashboard():
    return render_template("index.html")


@app.get("/api/glove-data")
def glove_data():
    """Return simulated flex-sensor and MPU6050 accelerometer readings."""
    return jsonify({
        "timestamp": datetime.now().strftime("%d %b %Y, %I:%M:%S %p"),
        "status": "Connected (Simulation)",
        "flex": {
            "thumb": random.randint(18, 92),
            "index": random.randint(15, 96),
            "middle": random.randint(15, 96),
            "ring": random.randint(15, 92),
            "little": random.randint(15, 88),
        },
        "accelerometer": {axis: round(random.uniform(-1.8, 1.8), 2) for axis in "xyz"},
    })


@app.post("/api/simulate-gesture")
def simulate_gesture():
    """Simulate deterministic gesture recognition and Telegram alert eligibility."""
    gesture = (request.get_json(silent=True) or {}).get("gesture", "")
    if gesture not in GESTURES:
        return jsonify({"ok": False, "message": "Unknown gesture"}), 400

    timestamp = datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
    alert_required = gesture in ALERT_GESTURES
    telegram = send_telegram_alert(gesture, timestamp) if alert_required else {
        "sent": False, "mode": "not_required", "message": "No alert required."
    }
    return jsonify({
        "ok": True,
        "gesture": gesture,
        "sentence": GESTURES[gesture],
        "confidence": 98,
        "glove_pose": GESTURE_POSES[gesture],
        "alert_required": alert_required,
        "telegram": telegram,
        "timestamp": timestamp,
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
