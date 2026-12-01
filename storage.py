import json
import os

DATA_FILE = "data.json"

DEFAULT_DATA = {
    "approved_users": [],
    "pm_warns": {},
    "gifs": {}
}


def _load():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump(DEFAULT_DATA, f, indent=4)
        return DEFAULT_DATA.copy()

    with open(DATA_FILE, "r") as f:
        return json.load(f)


def _save(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)


# =========================
# PM PERMIT (APPROVAL)
# =========================
def is_allowed(user_id: int) -> bool:
    data = _load()
    return user_id in data["approved_users"]


def allow_user(user_id: int):
    data = _load()
    if user_id not in data["approved_users"]:
        data["approved_users"].append(user_id)
        _save(data)


def disallow_user(user_id: int):
    data = _load()
    if user_id in data["approved_users"]:
        data["approved_users"].remove(user_id)
        _save(data)


# =========================
# PM WARNS
# =========================
def get_warns(user_id: int) -> int:
    data = _load()
    return data["pm_warns"].get(str(user_id), 0)


def set_warns(user_id: int, count: int):
    data = _load()
    data["pm_warns"][str(user_id)] = count
    _save(data)


def clear_warns(user_id: int):
    data = _load()
    data["pm_warns"].pop(str(user_id), None)
    _save(data)


# =========================
# GIF STORAGE
# =========================
def get_gif(key: str):
    data = _load()
    return data["gifs"].get(key)


def set_gif(key: str, value: str):
    data = _load()
    data["gifs"][key] = value
    _save(data)
# ================= AFK STATE =================

afk_data = {
    "enabled": False,
    "since": None,
    "reason": None,
    "dm_users": set()   # users who messaged during AFK
}
