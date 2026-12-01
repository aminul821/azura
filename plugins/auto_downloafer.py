from telethon import events
import subprocess
import os
import asyncio
import logging
import shutil
import tempfile
from urllib.parse import urlsplit

DOWNLOAD_DIR = "downloads"
POWERED = "🔥 Powered by Azura"
LOG = logging.getLogger("Azura")

os.makedirs(DOWNLOAD_DIR, exist_ok=True)

ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "instagram.com",
    "www.instagram.com",
    "m.instagram.com",
}

def is_video_link(text):
    try:
        parsed = urlsplit(text.strip())
        return (
            parsed.scheme in {"http", "https"}
            and parsed.hostname is not None
            and parsed.hostname.lower() in ALLOWED_HOSTS
        )
    except ValueError:
        return False

def download_video(url):
    temp_dir = tempfile.mkdtemp(prefix="azura-", dir=DOWNLOAD_DIR)
    outtmpl = os.path.join(temp_dir, "%(title).50s.%(ext)s")
    cmd = [
        "yt-dlp",
        "-f", "mp4/best",
        "--no-playlist",
        "-o", outtmpl,
        url
    ]
    try:
        subprocess.run(
            cmd,
            check=True,
            timeout=300,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except BaseException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise

    files = [
        os.path.join(temp_dir, name)
        for name in os.listdir(temp_dir)
        if os.path.isfile(os.path.join(temp_dir, name))
    ]
    if not files:
        shutil.rmtree(temp_dir, ignore_errors=True)
        return None
    return max(files, key=os.path.getctime)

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
            try:
                file_path = await asyncio.to_thread(download_video, text)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                LOG.warning("Video download failed: %s", exc)
                await event.reply("❌ Download failed.")
                return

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
            shutil.rmtree(os.path.dirname(file_path), ignore_errors=True)
