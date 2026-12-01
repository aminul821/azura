import logging
import time

from telethon import events

from config import ASSISTANT_NAME
from plugins.media_utils import resolve_saved_media

LOG = logging.getLogger("Azura")


def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.ping$"))
    async def ping_cmd(event):
        start = time.perf_counter()
        await client.get_me()
        latency = int((time.perf_counter() - start) * 1000)

        text = (
            f"⚡ **Pong!**\n\n"
            f"🤖 {ASSISTANT_NAME}\n"
            f"📶 Latency: `{latency} ms`"
        )

        try:
            media = await resolve_saved_media(client, "ping")
            if media:
                await event.delete()
                await client.send_file(event.chat_id, media, caption=text)
                return
        except Exception:
            LOG.exception("Could not send configured ping media.")

        try:
            await event.edit(text)
        except Exception:
            await event.delete()
            await client.send_message(event.chat_id, text)
