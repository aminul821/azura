from pyrogram import Client

# =====================================
# GET THESE FROM https://my.telegram.org
# =====================================

API_ID = 2530306
API_HASH = "5ceff6daaeaa909c7d0084d092bff94f"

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
