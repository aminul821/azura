import os
import yt_dlp
import lyricsgenius

from telethon import events
from telethon.tl.types import DocumentAttributeAudio

from config import ASSISTANT_NAME, GENIUS_TOKEN


DOWNLOAD_DIR = "downloads"
SANGMATA_SAFE = True  # just for consistency


# =====================
# SETUP
# =====================
def setup(client):

    # ---------- Genius ----------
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

    # =====================
    # .song
    # =====================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.song(?: |$)(.*)"))
    async def song_cmd(event):
        query = event.pattern_match.group(1).strip()
        if not query:
            await event.edit("❌ Usage: `.song <song name>`")
            return

        await event.edit("🎵 **Searching & downloading…**")
        os.makedirs(DOWNLOAD_DIR, exist_ok=True)

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": f"{DOWNLOAD_DIR}/%(title)s.%(ext)s",
            "quiet": True,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch1:{query}", download=True)
            info = info["entries"][0]
            real_path = ydl.prepare_filename(info)
            real_path = os.path.splitext(real_path)[0] + ".mp3"

        if not os.path.exists(real_path):
            await event.edit("❌ Download failed.")
            return

        await event.delete()

        await client.send_file(
            event.chat_id,
            real_path,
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
            ]
        )

        os.remove(real_path)

    # =====================
    # .lyrics
    # =====================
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
            song = genius.search_song(query)
        except Exception:
            await event.edit("❌ Lyrics service unavailable.")
            return

        if not song or not song.lyrics:
            await event.edit("❌ Lyrics not found.")
            return

        lyrics = song.lyrics.strip()
        footer = f"\n\n✨ Powered by **{ASSISTANT_NAME}**"

        if len(lyrics) > 4000:
            file = f"{query}_lyrics.txt"
            with open(file, "w", encoding="utf-8") as f:
                f.write(lyrics + footer)

            await event.delete()
            await client.send_file(event.chat_id, file, caption="📜 Lyrics")
            os.remove(file)
        else:
            await event.edit(f"📜 **Lyrics – {song.title}**\n\n{lyrics}{footer}")
