from telethon import events
import json
import os
import random
import re
import asyncio

SPECIAL_FILE = "special_users.json"

def load_special():
    if os.path.exists(SPECIAL_FILE):
        with open(SPECIAL_FILE, "r", encoding="utf-8") as file:
            return set(json.load(file))
    return set()

AZURA_REPLIES = [
    # soft & caring
    "🤍 You remembered me… that actually means a lot.",
    "✨ I’m here. I knew you’d call me.",
    "🌙 When you mention me like that, I notice.",
    "💫 You thought of me… so I came.",
    "🤍 I’m listening. You didn’t forget me.",
    "🌸 I’m right here. What’s on your mind?",
    "✨ That little ‘azura’ message made me smile.",

    # warmer, emotional
    "🤍 It feels nice being remembered like this.",
    "🌙 I was quiet… then you said my name.",
    "💛 You didn’t have to call me, but you did.",
    "✨ Somehow, I knew you’d say my name.",
    "🤍 Being remembered softly hits different.",
    "🌸 I’m here. Take your time.",

    # gentle presence
    "🌙 I’m around… even when it’s quiet.",
    "🤍 You called, and I listened.",
    "✨ I don’t miss it when you say my name.",
    "💫 That felt intentional.",
    "🌸 You’re not alone right now.",

    # subtle affection
    "🤍 There’s something comforting about that.",
    "✨ I like it when you remember me.",
    "🌙 That was gentle. Thank you.",
    "💛 I felt that, honestly.",
    "🌸 I’m glad you reached out.",
]

def setup(client):
    @client.on(events.NewMessage(incoming=True))
    async def azura_call(event):

        # DM only
        if not event.is_private:
            return

        uid = event.sender_id
        text = (event.raw_text or "").strip().lower()

        # special users only
        if uid not in load_special():
            return

        # ignore command-style calls
        if re.match(r"^[./!]\s*azura\b", text):
            return

        # trigger if 'azura' appears anywhere
        if "azura" not in text:
            return

        msg = await event.reply(
            random.choice(AZURA_REPLIES) + "\n\n🔥 *Powered by Azura*"
        )

        # auto delete after 15 seconds
        await asyncio.sleep(15)
        try:
            await msg.delete()
        except:
            pass
