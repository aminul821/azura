import json
import os
from telethon import events
from config import OWNER_ID, OWNER_USERNAME

DB = "data/analytics.json"
os.makedirs("data", exist_ok=True)
if not os.path.exists(DB):
    with open(DB, "w") as f:
        json.dump({"mentions": {}}, f)

def load():
    with open(DB) as f:
        return json.load(f)

def save(d):
    with open(DB, "w") as f:
        json.dump(d, f, indent=2)

def setup(client):

    @client.on(events.NewMessage(incoming=True))
    async def track(event):
        if not (event.is_group or event.is_channel):
            return
        if event.sender_id == OWNER_ID:
            return

        triggered = False

        # reply to your real msg
        if event.is_reply:
            rep = await event.get_reply_message()
            if rep and rep.sender_id == OWNER_ID and not rep.fwd_from:
                triggered = True

        # @username
        if not triggered and event.text:
            if f"@{OWNER_USERNAME.lower()}" in event.text.lower():
                triggered = True

        # click-mention
        if not triggered and event.message.entities:
            for ent in event.message.entities:
                if getattr(ent, "user_id", None) == OWNER_ID:
                    triggered = True
                    break

        if not triggered:
            return

        data = load()
        uid = str(event.sender_id)
        data["mentions"][uid] = data["mentions"].get(uid, 0) + 1
        save(data)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.(stats|topmentions)$"))
    async def stats(e):
        data = load()["mentions"]
        if not data:
            m = await e.respond("ℹ️ No tag data yet.")
            await e.delete()
            return

        top = sorted(data.items(), key=lambda x: x[1], reverse=True)[:10]
        lines = []
        for i, (uid, c) in enumerate(top, 1):
            lines.append(f"{i}. `{uid}` — **{c}**")

        txt = "📊 **Tag Analytics**\n\n" + "\n".join(lines) + "\n\n— **Azura**"
        await e.respond(txt)
        await e.delete()
