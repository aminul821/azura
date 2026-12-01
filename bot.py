from telethon import TelegramClient
from config import API_ID, API_HASH, BOT_TOKEN

bot = TelegramClient(
    "azura_bot",
    API_ID,
    API_HASH
)

async def start_bot():
    await bot.start(bot_token=BOT_TOKEN)
    me = await bot.get_me()
    print(f"🤖 Bot connected as: @{me.username}")
