import asyncio
import logging
from telethon import TelegramClient
from accounts import ACCOUNTS
from config import *
from bot import bot, start_bot
import os
import importlib

# =====================
# AZURA LOGGING ONLY
# =====================
logging.getLogger().handlers.clear()
logging.basicConfig(
    level=logging.INFO,
    format="Azura | %(levelname)s | %(message)s",
)
LOG = logging.getLogger("Azura")

clients = []


# =====================
# LOAD PLUGINS (OLD STYLE FIX)
# =====================
def load_plugins(client):
    for file in os.listdir("plugins"):
        if file.endswith(".py") and not file.startswith("_"):
            module = importlib.import_module(f"plugins.{file[:-3]}")
            if hasattr(module, "setup"):
                module.setup(client)


# =====================
# START SINGLE USER
# =====================
async def start_user(acc):

    user = TelegramClient(
        acc["session"],
        acc["api_id"],
        acc["api_hash"],
    )

    await user.start()
    me = await user.get_me()

    # 👇 identity attach
    user.name = acc["name"]
    user.me = me
    user.log_group = LOG_GROUP_ID  # same group

    LOG.info(f"👤 {user.name} logged in as: {me.first_name}")

    # load plugins for this user
    load_plugins(user)

    return user


# =====================
# MAIN
# =====================
async def main():

    LOG.info("🔥 Starting Azura Userbot (Multi-ID)...")

    # start helper bot
    await start_bot()

    # start all user accounts
    global clients
    clients = await asyncio.gather(
        *[start_user(acc) for acc in ACCOUNTS]
    )

    # load plugins for helper bot
    load_plugins(bot)

    LOG.info("✅ All plugins loaded")
    LOG.info("🔥 Azura is now running")

    # 🔔 restart log
    await bot.send_message(
        LOG_GROUP_ID,
        "🔄 **Azura Restarted (Multi-ID)**\n\n"
        f"👥 Accounts: {len(clients)}\n"
        "✅ All userbots active\n"
        "✅ Helper bot active"
    )

    # keep running
    await asyncio.Event().wait()


# =====================
# ENTRY POINT
# =====================
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        LOG.info("❌ Azura stopped")
