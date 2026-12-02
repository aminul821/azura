from telethon import events
from telethon import __version__ as telethon_version
from config import OWNER_NAME
import json
import os

SPECIAL_USERS_FILE = "special_users.json"

def load_special_users():
    if not os.path.exists(SPECIAL_USERS_FILE):
        return set()
    try:
        with open(SPECIAL_USERS_FILE, "r") as f:
            data = json.load(f)
            if isinstance(data, list):
                return set(data)
            return set()
    except Exception:
        return set()

def setup(client):

    async def show_intro(event):

        me = await client.get_me()
        bot_name = me.first_name or "Azura"

        SPECIAL_USERS = load_special_users()

        text = (
            f"✨ **Hello, I am Azura, {OWNER_NAME}'s personal assistant** ✨\n\n"
            f"🤖 A powerful **Telethon-based Userbot**\n"
            f"⚙️ Telethon Version: `{telethon_version}`\n\n"

            f"🧩 **Core Systems & Utilities**\n"
            f"• ⚡ Ping & Performance Monitor\n"
            f"• 🧹 Purge & Cleanup Tools\n"
            f"• 🛡 Admin & Moderation Commands\n"
            f"• 📊 Analytics & Activity Tracking\n"
            f"• 🧠 Smart Logger System\n\n"

            f"💬 **Chat & Interaction Features**\n"
            f"• 🔐 PM Permit System\n"
            f"• 💤 Strong AFK (Smart Auto Replies)\n"
            f"• 🎭 Animations & Fun Commands\n"
            f"• 🎞 GIF Manager\n\n"

            f"🎵 **Media & Content Tools**\n"
            f"• 🎶 Music / Song Downloader\n"
            f"• 🖼 Telegraph Uploader\n\n"

            f"👤 **User & Info Tools**\n"
            f"• 🧾 User Info & Lookup\n"
            f"• 🩺 Health Utilities\n"
            f"• 📖 Help System\n\n"

            f"👨‍💻 Created & maintained by "
            f"[{OWNER_NAME}](tg://user?id={me.id})\n\n"
            f"🔥 Powered by **Azura**"
        )

        # 🔐 Special user check (JSON-based)
        if event.is_reply:
            replied = await event.get_reply_message()
            if replied and replied.sender_id in SPECIAL_USERS:
                text += (
                    "\n\n🌙 **Wait…**\n"
                    "You’re marked as a **Special User** 👀\n\n"
                    "✨ There are some **hidden features** enabled just for you.\n"
                    "Try to find them out… 😉"
                )

        await event.edit(text)

    client.azura_show_intro = show_intro

    @client.on(events.NewMessage(outgoing=True, pattern=r"\\.intro$"))
    async def intro_handler(event):
        await show_intro(event)
