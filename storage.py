import json
import os
import tempfile
from pathlib import Path

DATA_FILE = "data.json"

DEFAULT_DATA = {
    "approved_users": [],
    "blocked_users": [],
    "pm_warns": {},
    "pm_max_warns": None,
    "gifs": {},
}


def _load():
    path = Path(DATA_FILE)
    if not path.exists():
        return json.loads(json.dumps(DEFAULT_DATA))

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError(f"{DATA_FILE} must contain a JSON object.")

    for key, default in DEFAULT_DATA.items():
        data.setdefault(key, json.loads(json.dumps(default)))
    return data


def _save(data):
    path = Path(DATA_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = file.name
            json.dump(data, file, indent=4)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def _update_access(user_id, approved=None, blocked=None):
    data = _load()
    user_id = int(user_id)
    approved_users = {int(value) for value in data["approved_users"]}
    blocked_users = {int(value) for value in data["blocked_users"]}
    if approved is True:
        approved_users.add(user_id)
        blocked_users.discard(user_id)
    elif approved is False:
        approved_users.discard(user_id)
    if blocked is True:
        blocked_users.add(user_id)
        approved_users.discard(user_id)
    elif blocked is False:
        blocked_users.discard(user_id)
    data["approved_users"] = sorted(approved_users)
    data["blocked_users"] = sorted(blocked_users)
    _save(data)


def is_allowed(user_id: int) -> bool:
    return int(user_id) in {int(value) for value in _load()["approved_users"]}


def allow_user(user_id: int):
    _update_access(user_id, approved=True)


def disallow_user(user_id: int):
    _update_access(user_id, approved=False)


def is_blocked(user_id: int) -> bool:
    return int(user_id) in {int(value) for value in _load()["blocked_users"]}


def block_user(user_id: int):
    _update_access(user_id, blocked=True)


def unblock_user(user_id: int):
    _update_access(user_id, blocked=False)


def get_approved_users():
    return sorted({int(value) for value in _load()["approved_users"]})


def get_blocked_users():
    return sorted({int(value) for value in _load()["blocked_users"]})


def get_warns(user_id: int) -> int:
    return int(_load()["pm_warns"].get(str(user_id), 0))


def set_warns(user_id: int, count: int):
    data = _load()
    data["pm_warns"][str(user_id)] = int(count)
    _save(data)


def clear_warns(user_id: int):
    data = _load()
    data["pm_warns"].pop(str(user_id), None)
    _save(data)


def get_all_warns():
    return {
        int(user_id): int(count)
        for user_id, count in _load()["pm_warns"].items()
    }


def get_pm_max_warns(default: int) -> int:
    value = _load()["pm_max_warns"]
    return int(value) if value is not None else int(default)


def set_pm_max_warns(count: int):
    if not 1 <= int(count) <= 20:
        raise ValueError("Warning limit must be between 1 and 20.")
    data = _load()
    data["pm_max_warns"] = int(count)
    _save(data)


def get_gif(key: str):
    return _load()["gifs"].get(key)


def set_gif(key: str, value: str):
    data = _load()
    data["gifs"][key] = value
    _save(data)


# ================= AFK STATE =================

afk_data = {
    "enabled": False,
    "since": None,
    "reason": None,
    "dm_users": set(),
}
