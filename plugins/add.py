from telethon import events
import json
import os

FILE = "special_users.json"

# =====================
# LOAD USERS
# =====================
def load_users():
    try:
        if os.path.exists(FILE):
            return set(json.load(open(FILE)))
    except:
        return set()
    return set()

# =====================
# SAVE USERS
# =====================
def save_users(users):
    with open(FILE, "w") as f:
        json.dump(list(users), f, indent=2)

# =====================
# SETUP
# =====================
def setup(client):

    # =====================
    # ADD USER
    # =====================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.add$"))
    async def add_user(e):

        if not e.is_private:
            await e.reply("❌ DM me use karo")
            return

        uid = e.chat_id
        users = load_users()

        if uid in users:
            await e.reply("⚠️ Already special user")
            return

        users.add(uid)
        save_users(users)

        await e.reply(f"✅ Added to special users\nID: `{uid}`")

    # =====================
    # REMOVE USER
    # =====================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.remove$"))
    async def remove_user(e):

        if not e.is_private:
            await e.reply("❌ DM me use karo")
            return

        uid = e.chat_id
        users = load_users()

        if uid not in users:
            await e.reply("⚠️ Not in special users")
            return

        users.remove(uid)
        save_users(users)

        await e.reply(f"❌ Removed\nID: `{uid}`")

    # =====================
    # LIST USERS
    # =====================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.list$"))
    async def list_users(e):

        users = load_users()

        if not users:
            await e.reply("📭 No special users")
            return

        text = "🌟 Special Users:\n\n"
        for u in users:
            text += f"• `{u}`\n"

        await e.reply(text)
