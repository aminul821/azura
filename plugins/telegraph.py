import logging
import os
import tempfile
import uuid

from telethon import events

import config

LOG = logging.getLogger("Azura")


def setup(client, bot):

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.tg$"))
    async def telegram_storage_cmd(event):

        if not event.reply_to_msg_id:
            return await event.edit("❌ Reply to a GIF / image / video")

        if not config.TG_STORAGE_CHANNEL:
            return await event.edit(
                "❌ Set `TG_STORAGE_CHANNEL` to a public channel username in `.env`."
            )

        reply = await event.get_reply_message()

        if not reply.media:
            return await event.edit("❌ No media found")

        await event.edit("📤 Uploading to your Telegram storage channel...")

        temp_path = None
        file_path = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=f"azura-{uuid.uuid4().hex}-",
                delete=False,
            ) as temp_file:
                temp_path = temp_file.name

            file_path = await reply.download_media(temp_path)
            if not file_path:
                await event.edit("❌ Could not download the replied-to media.")
                return

            channel = f"@{config.TG_STORAGE_CHANNEL}"
            uploaded_message = await bot.send_file(channel, file_path)
            link = f"https://t.me/{config.TG_STORAGE_CHANNEL}/{uploaded_message.id}"

            await event.edit(
                f"✅ **Telegram Media Link Created**\n\n{link}"
            )

        except Exception:
            LOG.exception("Telegram storage upload failed.")
            await event.edit(
                "❌ Could not upload to the Telegram storage channel. Confirm that "
                "`TG_STORAGE_CHANNEL` is a public channel and the helper bot is an "
                "admin with permission to post."
            )

        finally:
            for path in (temp_path, file_path):
                if path and os.path.exists(path):
                    os.remove(path)
