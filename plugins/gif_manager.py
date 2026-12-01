from telethon import events
from storage import set_gif
import logging

LOG = logging.getLogger("Azura")

def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.addping(?:\s+(.+))?$"))
    async def add_ping_gif(event):
        link = event.pattern_match.group(1)

        if not link:
            return await event.edit("❌ Usage: `.addping <telegraph_link>`")

        set_gif("ping", link.strip())

        await event.edit("✅ **Ping GIF link saved**")
        await log(f"🎞 Ping GIF updated\n{link}")

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.adddm(?:\s+(.+))?$"))
    async def add_pm_gif(event):
        link = event.pattern_match.group(1)

        if not link:
            return await event.edit("❌ Usage: `.adddm <telegraph_link>`")

        set_gif("pm", link.strip())

        await event.edit("✅ **PM Permit GIF link saved**")
        await log(f"🎞 PM Permit GIF updated\n{link}")
