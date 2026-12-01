from pyrogram import Client

API_ID = 2530306,
API_HASH = "5ceff6daaeaa909c7d0084d092bff94f"


with Client( "session_generator", api_id=API_ID, api_hash=API_HASH, in_memory=True ) as app:

session_string = app.export_session_string()

print("\n===============================")
print("YOUR SESSION STRING:\n")
print(session_string)
print("===============================\n")
