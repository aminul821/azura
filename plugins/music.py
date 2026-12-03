import asyncio
import os
import shutil
import tempfile
from pathlib import Path

import lyricsgenius
import yt_dlp
from telethon import events
from telethon.tl.types import DocumentAttributeAudio

from config import ASSISTANT_NAME, GENIUS_TOKEN, YT_DLP_COOKIES_FILE


def download_song(query, download_dir):
    options = {
        "format": "bestaudio/best",
        "outtmpl": str(Path(download_dir) / "%(title)s.%(ext)s"),
        "quiet": True,
        "js_runtimes": {"deno": {}},
        "remote_components": ["ejs:github"],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }
    if YT_DLP_COOKIES_FILE and Path(YT_DLP_COOKIES_FILE).is_file():
        options["cookiefile"] = YT_DLP_COOKIES_FILE
    with yt_dlp.YoutubeDL(options) as ydl:
        result = ydl.extract_info(f"ytsearch1:{query}", download=True)
        entries = result.get("entries") or []
        if not entries or entries[0] is None:
            raise RuntimeError("No matching song found")
        info = entries[0]
        path = Path(ydl.prepare_filename(info)).with_suffix(".mp3")
    if not path.exists():
        raise RuntimeError("Download output was not created")
    return info, path


def setup(client):
    genius = (
        lyricsgenius.Genius(
            GENIUS_TOKEN,
            skip_non_songs=True,
            excluded_terms=["(Remix)", "(Live)"],
            remove_section_headers=True,
        )
        if GENIUS_TOKEN
        else None
    )

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.song(?: |$)(.*)"))
    async def song_cmd(event):
        query = event.pattern_match.group(1).strip()
        if not query:
            await event.edit("❌ Usage: `.song <song name>`")
            return

        await event.edit("🎵 **Searching & downloading…**")
        download_dir = Path(tempfile.mkdtemp(prefix="azura-song-"))
        try:
            info, path = await asyncio.to_thread(download_song, query, download_dir)
            await event.delete()
            await client.send_file(
                event.chat_id,
                str(path),
                caption=(
                    f"🎧 **{info.get('title', 'Unknown')}**\n"
                    f"⏱ Duration: {info.get('duration_string', 'N/A')}\n\n"
                    f"✨ Powered by **{ASSISTANT_NAME}**"
                ),
                attributes=[
                    DocumentAttributeAudio(
                        duration=info.get("duration", 0),
                        title=info.get("title", "Unknown"),
                        performer=info.get("uploader", "Unknown"),
                    )
                ],
            )
        except Exception:
            await event.edit("❌ Download failed.")
        finally:
            shutil.rmtree(download_dir, ignore_errors=True)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.lyrics(?: |$)(.*)"))
    async def lyrics_cmd(event):
        query = event.pattern_match.group(1).strip()
        if not query:
            await event.edit("❌ Usage: `.lyrics <song name>`")
            return
        if genius is None:
            await event.edit("❌ Set GENIUS_TOKEN to enable lyrics lookup.")
            return

        await event.edit("📜 **Fetching lyrics…**")
        try:
            song = await asyncio.to_thread(genius.search_song, query)
        except Exception:
            await event.edit("❌ Lyrics service unavailable.")
            return

        if not song or not song.lyrics:
            await event.edit("❌ Lyrics not found.")
            return

        lyrics = song.lyrics.strip()
        footer = f"\n\n✨ Powered by **{ASSISTANT_NAME}**"
        message = f"📜 **Lyrics – {song.title}**\n\n{lyrics}{footer}"
        if len(message) <= 4096:
            await event.edit(message)
            return

        file_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix="_lyrics.txt",
                delete=False,
            ) as file:
                file.write(lyrics + footer)
                file_path = file.name
            await event.delete()
            await client.send_file(event.chat_id, file_path, caption="📜 Lyrics")
        finally:
            if file_path:
                try:
                    os.remove(file_path)
                except FileNotFoundError:
                    pass
