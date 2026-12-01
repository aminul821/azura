import time
from telethon import events
from storage import get_gif
from config import ASSISTANT_NAME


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

        gif = get_gif("ping")

        if gif:
            try:
                await event.delete()
                await client.send_message(
                    event.chat_id,
                    text,
                    file=gif
                )
                return
            except Exception:
                await client.send_message(event.chat_id, text)
                return

        try:
            await event.edit(text)
        except Exception:
            await event.delete()
            await client.send_message(event.chat_id, text)
