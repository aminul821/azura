
from telethon.sync import TelegramClient
from telethon.sessions import StringSession

API_ID = 2530306
API_HASH = "5ceff6daaeaa909c7d0084d092bff94f"

with TelegramClient(
    StringSession(),
    API_ID,
    API_HASH
) as client:

    print("\nYour Telegram String Session:\n")
    print(client.session.save())

