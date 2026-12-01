from telethon import events
import asyncio
import json
import os

# -------------------------
# CONFIG
# -------------------------
SPECIAL_USERS_FILE = "special_users.json"
DELETE_AFTER = 15  # seconds

# Nickname → User ID mapping (FILL THESE CORRECTLY)
NICKNAMES = {
    "fairy": 8183832024,
    "cutie": 7188625657,
    "jenni": 8251320278,
}

WAITING_SECRET = set()

# -------------------------
# HELPERS
# -------------------------
def load_special_users():
    if not os.path.exists(SPECIAL_USERS_FILE):
        return set()
    try:
        with open(SPECIAL_USERS_FILE, "r") as f:
            data = json.load(f)
            if isinstance(data, list):
                return set(data)
    except Exception:
        pass
    return set()

async def auto_delete(msg):
    await asyncio.sleep(DELETE_AFTER)
    try:
        await msg.delete()
    except Exception:
        pass

# -------------------------
# MAIN PLUGIN
# -------------------------
def setup(client):

    @client.on(events.NewMessage(incoming=True))
    async def hidden_handler(event):

        if not event.is_private or not event.text:
            return

        sender = await event.get_sender()
        uid = sender.id
        text = event.text.lower().strip()

        SPECIAL_USERS = load_special_users()

        # Only special users
        if uid not in SPECIAL_USERS:
            return

        # -----------------
        # .azura
        # -----------------
        if text == ".azura":
            msg = await event.reply(
                "🌙 I’m here.\n\n"
                "Some people don’t need to call out loud to be heard.\n"
                "You were noticed long before you asked.\n\n"
                "Stay gentle… you matter ✨"
            )
            asyncio.create_task(auto_delete(msg))
            return

        # -----------------
        # .pingowner
        # -----------------
        if text == ".pingowner":
            name = sender.first_name or "Someone"

            msg = await event.reply(
                "🌙 I’ve noted it.\n"
                "He’ll know you were missing him."
            )
            asyncio.create_task(auto_delete(msg))

            await client.send_message(
                "me",
                f"⭐ **SPECIAL USER ALERT**\n\n"
                f"👤 {name}\n"
                f"🆔 `{uid}`\n\n"
                f"was missing you."
            )
            return

        # -----------------
        # .secret start
        # -----------------
        if text == ".secret":
            WAITING_SECRET.add(uid)
            msg = await event.reply(
                "🌙 Tell me the **correct nickname** my owner gave you."
            )
            asyncio.create_task(auto_delete(msg))
            return

        # -----------------
        # .secret answer (STRICT)
        # -----------------
        if uid in WAITING_SECRET:
            nickname = text

            # correct nickname but wrong user
            if nickname in NICKNAMES and NICKNAMES[nickname] != uid:
                msg = await event.reply(
                    "No… he doesn’t call you this 🌑"
                )
                asyncio.create_task(auto_delete(msg))
                return

            # correct nickname + correct user
            if nickname in NICKNAMES and NICKNAMES[nickname] == uid:
                WAITING_SECRET.discard(uid)

                if nickname == "fairy":
                    reply = "🧚‍♀️ You are the **closest person** Aminul has."
                elif nickname == "cutie":
                    reply = "💖 You are the **most valuable person** Aminul has."
                elif nickname == "jenni":
                    reply = "✨ You are his **best**… don’t you know that already?"

                msg = await event.reply(reply)
                asyncio.create_task(auto_delete(msg))
                return

            # anything else → keep locked
            msg = await event.reply(
                "No… tell me the **correct nickname** my owner gave you 🌑"
            )
            asyncio.create_task(auto_delete(msg))
            return
