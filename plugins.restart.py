import os
import sys
from telethon import events
from bot import bot
from config import LOG_GROUP_ID, ASSISTANT_NAME


def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.restart$"))
    async def restart_cmd(event):

        text = f"♻️ **{ASSISTANT_NAME} restarting…**"

        try:
            await event.edit(text)
        except Exception:
            try:
                await event.delete()
            except Exception:
                pass
            await client.send_message(event.chat_id, text)

        # log restart
        try:
            await bot.send_message(
                LOG_GROUP_ID,
                f"♻️ **Restart Triggered**\n\n👤 By Owner"
            )
        except Exception:
            pass

        # execv = real restart
        os.execv(sys.executable, [sys.executable] + sys.argv)
