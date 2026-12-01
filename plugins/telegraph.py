import os
import uuid
import requests

from telethon import events
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument


def upload_to_telegraph(file_path):
    """
    Upload file to Telegraph and return link
    """
    url = "https://telegra.ph/upload"
    with open(file_path, "rb") as f:
        response = requests.post(url, files={"file": f})

    result = response.json()
    if not result or "src" not in result[0]:
        return None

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

        # temp file
        temp_name = f"/tmp/azura_{uuid.uuid4().hex}"

        try:
            file_path = await reply.download_media(temp_name)
            link = upload_to_telegraph(file_path)

            if not link:
                return await event.edit("❌ Telegraph upload failed")

            await event.edit(
                f"✅ **Telegraph Link Created**\n\n{link}"
            )

        except Exception as e:
            await event.edit(f"❌ Error: `{e}`")

        finally:
            try:
                os.remove(file_path)
            except Exception:
                pass
