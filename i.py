from pyrogram import Client
from config import API_HASH, API_ID


with Client(
    "session_generator",
    api_id=API_ID,
    api_hash=API_HASH,
    in_memory=True,
) as app:
    session_string = app.export_session_string()

print("Session string generated.")
print(session_string)
