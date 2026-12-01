import os

from dotenv import load_dotenv

load_dotenv()


def _int_setting(name, default=None):
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc


API_ID = _int_setting("API_ID", 0)
API_HASH = os.getenv("API_HASH", "").strip()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
LOG_GROUP_ID = _int_setting("LOG_GROUP_ID")
TG_STORAGE_CHANNEL = os.getenv("TG_STORAGE_CHANNEL", "").strip().lstrip("@")
OWNER_ID = _int_setting("OWNER_ID")
OWNER_NAME = os.getenv("OWNER_NAME", "Azura owner")
OWNER_USERNAME = os.getenv("OWNER_USERNAME", "").lstrip("@")
ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "Azura")
SESSION_NAMES = os.getenv("SESSION_NAMES", "main,alt")

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "").strip()
GENIUS_TOKEN = os.getenv("GENIUS_TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
HF_API_KEY = os.getenv("HF_API_KEY", "").strip()

BOT_DM_ALERT = os.getenv("BOT_DM_ALERT", "true").lower() in {"1", "true", "yes"}
MAX_PM_WARN = _int_setting("MAX_PM_WARN", 3)
PM_WARNING_TEXT = (
    "⚠️ **{assistant} — PM Security** ⚠️\n\n"
    "Hello,\n"
    "This inbox is protected by **{assistant}**, "
    "the personal assistant of **{owner}**.\n\n"
    "You are not approved to DM yet.\n"
    "Warnings: {warn}/{max}\n\n"
    "❌ Continued spam will result in a block.\n"
    "✅ Please wait for approval."
)
PING_GIF_KEY = "ping"
PM_GIF_KEY = "pm"
AFK_SPECIAL_USERS = {}
AI_COOLDOWN = _int_setting("AI_COOLDOWN", 20)
AI_MEMORY_LIMIT = _int_setting("AI_MEMORY_LIMIT", 12)


def validate_configuration():
    required = {
        "API_ID": API_ID,
        "API_HASH": API_HASH,
        "BOT_TOKEN": BOT_TOKEN,
        "LOG_GROUP_ID": LOG_GROUP_ID,
        "OWNER_ID": OWNER_ID,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        names = ", ".join(missing)
        raise RuntimeError(f"Missing required configuration: {names}. Set them in .env.")
