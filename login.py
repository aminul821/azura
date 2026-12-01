from telethon import TelegramClient
from config import API_ID, API_HASH

with TelegramClient("userbot", API_ID, API_HASH) as client:
    print("Azura logged in successfully.")
