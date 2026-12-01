# plugins/ask_azura.py

from telethon import events
from ddgs import DDGS
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
import logging

logger = logging.getLogger("Azura")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (AzuraBot/1.0)"
}

MAX_SOURCES = 3
MIN_TEXT_LEN = 300
TG_LIMIT = 4000


# ---------------------------
# Safe send long messages
# ---------------------------
async def send_long_message(event, text, limit=TG_LIMIT):
    for i in range(0, len(text), limit):
        await event.reply(text[i:i + limit])


# ---------------------------
# Fetch full webpage text
# ---------------------------
def fetch_page_text(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return None

        soup = BeautifulSoup(r.text, "html.parser")

        for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
            tag.decompose()

        text = " ".join(p.get_text(" ", strip=True) for p in soup.find_all("p"))
        text = " ".join(text.split())

        return text if len(text) >= MIN_TEXT_LEN else None

    except Exception as e:
        logger.warning(f"Fetch failed {url}: {e}")
        return None


# ---------------------------
# Simple extractive summary
# ---------------------------
def summarize(text, max_sentences=6):
    sentences = text.split(". ")
    return ". ".join(sentences[:max_sentences]) + "."


# ---------------------------
# Merge summaries (dedupe)
# ---------------------------
def merge_summaries(summaries):
    seen = set()
    merged = []

    for text in summaries:
        for s in text.split("."):
            s = s.strip()
            if len(s) < 40:
                continue
            key = s.lower()
            if key not in seen:
                seen.add(key)
                merged.append(s)

    return ". ".join(merged) + "."


# ---------------------------
# Translate to Hindi
# ---------------------------
def to_hindi(text):
    try:
        return GoogleTranslator(source="auto", target="hi").translate(text)
    except Exception as e:
        logger.warning(f"Translation failed: {e}")
        return text


# ===========================
# TELETHON HANDLER
# ===========================
def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.ask(h)? (.+)$"))
    async def ask_azura(event):
        force_hindi = bool(event.pattern_match.group(1))
        query = event.pattern_match.group(2).strip()

        await event.reply("📚 Multiple websites padh rahi hoon, thoda wait...")

        collected = []

        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=8))

            for r in results:
                if len(collected) >= MAX_SOURCES:
                    break

                url = r.get("href") or r.get("url")
                if not url:
                    continue

                page_text = fetch_page_text(url)
                if not page_text:
                    continue

                summary = summarize(page_text)
                collected.append(summary)
                logger.info(f"Source added: {url}")

            if not collected:
                raise Exception("No usable sources")

            merged = merge_summaries(collected)

            if force_hindi:
                merged = to_hindi(merged)

            reply = (
                "🧠 **Multi-source merged explanation:**\n\n"
                f"{merged}"
            )

            await send_long_message(event, reply)
            return

        except Exception as e:
            logger.warning(f"Ask Azura failed: {e}")

        await event.reply(
            "😕 Mujhe reliable sources se complete answer nahi mil paaya.\n"
            "Aap chaho to main is topic ko **simple Hindi notes style** "
            "me khud explain kar sakti hoon 🙂"
        )
