from pyrogram import Client
from config import API_HASH, API_ID

# =====================================
# GET THESE FROM https://my.telegram.org
# =====================================

# =====================================
# SESSION GENERATOR
# =====================================

app = Client(
    "my_account",
    api_id=API_ID,
    api_hash=API_HASH,
    in_memory=True
)

with app:
    session_string = app.export_session_string()

print("\n==============================")
print("YOUR SESSION STRING:\n")
print(session_string)
print("\n==============================")
