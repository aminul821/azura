from telethon import events
import subprocess
import os
import re
import asyncio

DOWNLOAD_DIR = "downloads"
POWERED = "🔥 Powered by Azura"

os.makedirs(DOWNLOAD_DIR, exist_ok=True)

YOUTUBE_REGEX = r"(youtube\.com|youtu\.be)"
INSTAGRAM_REGEX = r"(instagram\.com)"

def is_video_link(text):
    return re.search(YOUTUBE_REGEX, text) or re.search(INSTAGRAM_REGEX, text)

def download_video(url):
    outtmpl = os.path.join(DOWNLOAD_DIR, "%(title).50s.%(ext)s")
    cmd = [
        "yt-dlp",
        "-f", "mp4/best",
        "-o", outtmpl,
        url
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    files = sorted(
        [os.path.join(DOWNLOAD_DIR, f) for f in os.listdir(DOWNLOAD_DIR)],
        key=os.path.getctime,
        reverse=True
    )
    return files[0] if files else None

def setup(client):

    @client.on(events.NewMessage(incoming=True))
    async def auto_download(event):

        # 🔒 DM ONLY
        if not event.is_private:
            return

        if not event.text:
            return

        text = event.raw_text.strip()

        if not is_video_link(text):
            return

        # typing…
        async with client.action(event.chat_id, "upload_video"):
            file_path = await asyncio.to_thread(download_video, text)

        if not file_path or not os.path.exists(file_path):
            await event.reply("❌ Download failed.")
            return

        try:
            await client.send_file(
                event.chat_id,
                file_path,
                caption=POWERED
            )
        finally:
            try:
                os.remove(file_path)
            except:
                pass
