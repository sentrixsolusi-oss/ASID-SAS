import os
import sys

from pathlib import Path


APP_NAME = "ASID Security Alert System"
APP_VERSION = "2.0.0"

SERVER_URL = os.getenv(
    "SAS_SERVER_URL",
    "https://asid-sas-production.up.railway.app"
).rstrip("/")

WS_URL = (
    SERVER_URL
    .replace("https://", "wss://", 1)
    .replace("http://", "ws://", 1)
    + "/ws/device/"
)

DEVICE_TOKEN = os.getenv(
    "SAS_DEVICE_TOKEN",
    ""
)

STATUS_API = f"{SERVER_URL}/api/device/status/"
QUEUE_API = f"{SERVER_URL}/api/device/queue/"
ACTION_API = f"{SERVER_URL}/api/device/action/"

RECONNECT_INTERVAL = 5
ALARM_GAP = 2
ALARM_REPEATS = 4
REQUEST_TIMEOUT = 10
QUEUE_POLL_INTERVAL = 3

BASE_DIR = Path(
    getattr(
        sys,
        "_MEIPASS",
        Path(__file__).resolve().parent
    )
)

AUDIO_DIR = BASE_DIR / "audio"
ASSETS_DIR = BASE_DIR / "assets"

AUDIO_FILES = {
    "A": "metal_detector_exit.mp3",
    "B": "warehouse_incoming.mp3",
    "C": "warehouse_outgoing.mp3",
    "D": "security_assistance.mp3",
}

AUDIO_INTROS = {
    "A": "intro_metal_detector.wav",
    "B": "intro_warehouse_incoming.wav",
    "C": "intro_warehouse_outgoing.wav",
    "D": "intro_security_assistance.wav",
}
