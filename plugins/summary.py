from collections import Counter
from datetime import datetime, timedelta, timezone
import re

from sumy.nlp.tokenizers import Tokenizer
from sumy.parsers.plaintext import PlaintextParser
from sumy.summarizers.lsa import LsaSummarizer
from telethon import events


def clean_text(text):
    return re.sub(r"http\S+", "", text).strip()


def generate_summary(messages):
    text = ". ".join(messages)
    parser = PlaintextParser.from_string(text, Tokenizer("english"))
    sentences = list(LsaSummarizer()(parser.document, 5))
    if sentences:
        return " ".join(str(sentence) for sentence in sentences)
    return " ".join(messages[:5])


async def send_long_message(event, text):
    for start in range(0, len(text), 4000):
        await event.reply(text[start : start + 4000])


def setup(client):
    # This state belongs to this Telegram account only.
    active_chat = None

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.set$"))
    async def set_group(event):
        nonlocal active_chat

        me = await client.get_me()
        if event.sender_id != me.id:
            return

        active_chat = event.chat_id
        await event.reply("✅ Group locked for summary")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.summary(?: (.*))?$"))
    async def summary(event):
        me = await client.get_me()
        if event.sender_id != me.id:
            return

        if active_chat is None:
            return await event.reply("❌ Use .set first")

        time_limit = None
        target_user = None
        args = event.pattern_match.group(1) or ""

        for arg in args.split():
            if arg.endswith("h") and arg[:-1].isdigit():
                time_limit = datetime.now(timezone.utc) - timedelta(hours=int(arg[:-1]))
            elif arg.isdigit():
                target_user = int(arg)

        messages = []
        user_counts = Counter()
        user_names = {}

        async for message in client.iter_messages(active_chat, limit=250):
            if message.sender and message.sender.bot:
                continue
            if not message.text:
                continue
            if time_limit and message.date < time_limit:
                continue
            if target_user and message.sender_id != target_user:
                continue

            text = clean_text(message.text)
            if len(text) < 5:
                continue

            messages.append(text)
            user_counts[message.sender_id] += 1
            if message.sender_id not in user_names:
                sender = await message.get_sender()
                user_names[message.sender_id] = getattr(sender, "first_name", "User")

        if not messages:
            return await event.reply("⚠️ No useful messages found")

        try:
            overview = generate_summary(messages)
        except (LookupError, ValueError):
            # Keep the result factual even if the local NLP tokenizer is unavailable.
            overview = " ".join(messages[:5])

        top_users = "".join(
            f"• {user_names.get(user_id, 'User')} → {count} msgs\n"
            for user_id, count in user_counts.most_common(5)
        )
        result = (
            "📄 **Azura Summary**\n\n"
            f"📝 Overview:\n{overview}\n\n"
            f"👥 Active Users:\n{top_users}\n"
            f"📊 Messages Analyzed: {len(messages)}"
        )
        await send_long_message(event, result)
