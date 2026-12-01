from telethon import events
from datetime import datetime, timedelta, timezone
from collections import Counter
import re
import random
import nltk

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt_tab')
# 🔥 SUMY IMPORT
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer

ACTIVE_CHAT = None

def setup(client):

    # =====================
    # CLEAN TEXT
    # =====================
    def clean_text(text):
        text = re.sub(r"http\S+", "", text)
        return text.strip()

    # =====================
    # REAL SUMMARY (SUMY)
    # =====================
    def generate_summary(messages):
        text = ". ".join(messages)

        parser = PlaintextParser.from_string(text, Tokenizer("english"))
        summarizer = LsaSummarizer()

        summary_sentences = summarizer(parser.document, 5)

        return " ".join(str(s) for s in summary_sentences)

    # =====================
    # AI REWRITE (200+ chars)
    # =====================
    def rewrite_summary(text):
        if not text:
            return "No meaningful discussion detected."

        if len(text) < 200:
            text = text + " " + text

        text = text[:400]

        templates = [
            f"The discussion in the group primarily revolved around the following: {text}",
            f"In recent messages, users actively discussed several points. Overall, {text}",
            f"The conversation highlights ongoing communication among participants. In summary, {text}",
        ]

        return random.choice(templates)

    # =====================
    # SAFE SEND
    # =====================
    async def send_long_message(event, text):
        MAX = 4000
        parts = [text[i:i+MAX] for i in range(0, len(text), MAX)]

        for part in parts:
            await event.reply(part)

    # =====================
    # SET
    # =====================
    @client.on(events.NewMessage(pattern=r"\.set"))
    async def set_group(event):
        me = await client.get_me()
        if event.sender_id != me.id:
            return

        global ACTIVE_CHAT
        ACTIVE_CHAT = event.chat_id

        await event.reply("✅ Group locked for smart summary")

    # =====================
    # SUMMARY
    # =====================
    @client.on(events.NewMessage(pattern=r"\.summary(?: (.*))?"))
    async def summary(event):
        me = await client.get_me()
        if event.sender_id != me.id:
            return

        global ACTIVE_CHAT

        if not ACTIVE_CHAT:
            return await event.reply("❌ Use .set first")

        args = event.pattern_match.group(1)

        time_limit = None
        target_user = None

        if args:
            for arg in args.split():
                if arg.endswith("h"):
                    time_limit = datetime.now(timezone.utc) - timedelta(
                        hours=int(arg.replace("h",""))
                    )
                elif arg.isdigit():
                    target_user = int(arg)

        messages = []
        user_counts = Counter()
        user_names = {}

        async for msg in client.iter_messages(ACTIVE_CHAT, limit=250):

            # ❌ ignore bots
            if msg.sender and msg.sender.bot:
                continue

            if not msg.text:
                continue

            if time_limit and msg.date < time_limit:
                continue

            if target_user and msg.sender_id != target_user:
                continue

            text = clean_text(msg.text)

            if len(text) < 5:
                continue

            messages.append(text)

            uid = msg.sender_id
            user_counts[uid] += 1

            if uid not in user_names:
                sender = await msg.get_sender()
                user_names[uid] = getattr(sender, "first_name", "User")

        if not messages:
            return await event.reply("⚠️ No useful messages found")

        # 🔥 REAL SUMMARY
        core_summary = generate_summary(messages)

        # 🤖 AI REWRITE
        ai_summary = rewrite_summary(core_summary)

        # 👥 USERS
        top_users = user_counts.most_common(5)
        user_text = ""
        for uid, count in top_users:
            name = user_names.get(uid, "User")
            user_text += f"• {name} → {count} msgs\n"

        # 🧾 FINAL OUTPUT
        result = f"""
📄 **Azura Smart Summary**

🤖 Overview:
{ai_summary}

👥 Active Users:
{user_text}

📊 Messages Analyzed: {len(messages)}
"""

        await send_long_message(event, result)
