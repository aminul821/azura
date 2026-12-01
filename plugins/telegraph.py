import asyncio
import logging
import os
import tempfile
import uuid
import requests

from telethon import events

LOG = logging.getLogger("Azura")


def upload_to_telegraph(file_path):
    """
    Upload file to Telegraph and return link
    """
    url = "https://telegra.ph/upload"
    with open(file_path, "rb") as file:
        response = requests.post(url, files={"file": file}, timeout=(5, 30))
    response.raise_for_status()

    result = response.json()
    if (
        not isinstance(result, list)
        or not result
        or not isinstance(result[0], dict)
        or "src" not in result[0]
    ):
        raise ValueError("Telegraph returned an invalid upload response.")

    return "https://telegra.ph" + result[0]["src"]


def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.tg$"))
    async def telegraph_cmd(event):

        if not event.reply_to_msg_id:
            return await event.edit("❌ Reply to a GIF / image / video")

        reply = await event.get_reply_message()

        if not reply.media:
            return await event.edit("❌ No media found")

        await event.edit("📤 Uploading to Telegraph...")

        file_path = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=f"azura-{uuid.uuid4().hex}-",
                delete=False,
            ) as temp_file:
                temp_name = temp_file.name

            file_path = await reply.download_media(temp_name)
            if not file_path:
                await event.edit("❌ Could not download the replied-to media.")
                return

            link = await asyncio.to_thread(upload_to_telegraph, file_path)

            await event.edit(
                f"✅ **Telegraph Link Created**\n\n{link}"
            )

        except requests.RequestException:
            LOG.exception("Telegraph upload failed due to a network or HTTP error.")
            await event.edit(
                "❌ Could not reach Telegraph. Check the host/container internet "
                "connection and try again."
            )
        except Exception:
            LOG.exception("Telegraph upload failed.")
            await event.edit("❌ Telegraph upload failed. Check the service logs.")

        finally:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
