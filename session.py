
from telethon.sync import TelegramClient
from telethon.sessions import StringSession
from config import API_HASH, API_ID

with TelegramClient(
    StringSession(),
    API_ID,
    API_HASH
) as client:

    print("\nYour Telegram String Session:\n")
    print(client.session.save())

