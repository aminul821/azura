from telethon import events
from datetime import datetime, timedelta
from collections import Counter
import re

ACTIVE_CHAT = None
START_MSG_ID = None

def setup(client):

    # 🔹 SET GROUP
    @client.on(events.NewMessage(pattern=r"\.set", outgoing=True))
    async def set_group(event):
        global ACTIVE_CHAT, START_MSG_ID

        ACTIVE_CHAT = event.chat_id
        START_MSG_ID = event.id

        print("🔥 SET TRIGGERED")
        await event.reply("✅ Group locked for summary")

    # 🔹 CLEAN TEXT
    def clean_text(text):
        text = text.lower()
        text = re.sub(r"http\S+", "", text)
        text = re.sub(r"[^a-zA-Z0-9 ]", "", text)
        return text

    # 🔹 IMPORTANT EXTRACTION
    def get_important(messages):
        words_all = []
        important = []

        for msg in messages:
            clean = clean_text(msg)
            words = clean.split()
            words_all.extend(words)

            if any(x in clean for x in ["urgent", "important", "deadline", "meeting", "call"]):
                important.append(msg)

        keywords = [w for w, _ in Counter(words_all).most_common(5)]
        return important[:5], keywords

    # 🔹 SUMMARY
    @client.on(events.NewMessage(pattern=r"\.summary(?: (.*))?", outgoing=True))
    async def summary(event):
        global ACTIVE_CHAT, START_MSG_ID

        args = event.pattern_match.group(1)

        force = False
        time_limit = None
        target_user = None

        if args:
            for arg in args.split():
                if arg.endswith("h"):
                    time_limit = datetime.now() - timedelta(hours=int(arg.replace("h","")))
                    force = True
                elif arg.isdigit():
                    target_user = int(arg)
                    force = True

        # 🔒 LOCK MODE
        if not force:
            if event.chat_id != ACTIVE_CHAT:
                return
            if not START_MSG_ID:
                return await event.reply("❌ Use .set first")

        start_id = START_MSG_ID if event.chat_id == ACTIVE_CHAT else 0

        messages = []
        users = {}

        async for msg in client.iter_messages(event.chat_id, min_id=start_id):
            if not msg.text:
                continue

            if time_limit and msg.date < time_limit:
                continue

            if target_user and msg.sender_id != target_user:
                continue

            if len(msg.text.strip()) < 3:
                continue

            messages.append(msg.text)

            uid = msg.sender_id
            users[uid] = users.get(uid, 0) + 1

            if len(messages) >= 150:
                break

        if not messages:
            return await event.reply("⚠️ No messages found")

        important, keywords = get_important(messages)

        user_stats = "\n".join(
            [f"{u} → {c} msgs" for u,c in sorted(users.items(), key=lambda x:-x[1])[:5]]
        )

        result = f"""
📄 **Smart Summary**

🧠 Topics:
{', '.join(keywords)}

📌 Important:
{chr(10).join(['• '+m for m in important]) if important else "No strong signals"}

👥 Users:
{user_stats}

📊 Total: {len(messages)}
"""

        await event.reply(result)
