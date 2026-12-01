import re
from pathlib import Path

from config import API_HASH, API_ID, SESSION_NAMES


def build_accounts(session_names=SESSION_NAMES):
    names = [name.strip() for name in session_names.split(",") if name.strip()]
    if not names:
        raise ValueError("SESSION_NAMES must contain at least one session name.")
    if len(names) > 2:
        raise ValueError("Azura supports up to two user sessions.")
    if len(names) != len(set(names)):
        raise ValueError("SESSION_NAMES cannot contain duplicates.")

    accounts = []
    for name in names:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError(
                "Session names may contain only letters, numbers, underscores, and hyphens."
            )
        accounts.append(
            {
                "name": name,
                "api_id": API_ID,
                "api_hash": API_HASH,
                "session": str(Path("sessions") / name),
            }
        )
    return accounts


ACCOUNTS = build_accounts()
