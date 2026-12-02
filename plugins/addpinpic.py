import logging
import shutil
import tempfile
from pathlib import Path

from telethon import events

import config
from storage import set_gif


LOG = logging.getLogger("Azura")


def setup(client, bot=None):
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.addpinpic$"))
    async def add_pin_pic(event):
        if not event.is_reply:
            await event.edit("Reply to a GIF or image with `.addpinpic`.")
            return
        if not config.TG_STORAGE_CHANNEL:
            await event.edit("Set TG_STORAGE_CHANNEL before using `.addpinpic`.")
            return
        if bot is None:
            await event.edit("❌ The helper bot is unavailable; media could not be stored.")
            return

        replied = await event.get_reply_message()
        if replied is None or not replied.media:
            await event.edit("Reply to a GIF or image with `.addpinpic`.")
            return

        await event.edit("📌 Saving media for ping and PM permit…")
        temp_dir = Path(tempfile.mkdtemp(prefix="azura-pinpic-"))
        try:
            extension = getattr(replied.file, "ext", None) or ""
            local_file = await client.download_media(
                replied, file=str(temp_dir / f"media{extension}")
            )
            if not local_file:
                raise RuntimeError("Telegram did not return a downloaded media path")

            # Keep Telegram\'s animated-media attributes so GIFs remain inline media,
            # rather than being converted into generic file attachments.
            send_options = {"force_document": False}
            if getattr(replied, "document", None):
                send_options["attributes"] = replied.document.attributes
            if getattr(replied, "video", False):
                send_options["supports_streaming"] = True
            stored = await bot.send_file(
                config.TG_STORAGE_CHANNEL, local_file, **send_options
            )
            source = f"https://t.me/{config.TG_STORAGE_CHANNEL}/{stored.id}"
            set_gif("ping", source)
            set_gif("pm", source)
        except Exception:
            LOG.exception("Could not save replied media as ping and PM permit media.")
            await event.edit("❌ Could not save this media. Check the storage-channel permissions.")
            return
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        await event.edit("✅ This media is now set for both `.ping` and PM permit warnings.")
