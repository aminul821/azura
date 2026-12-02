from telethon import events
from config import OWNER_ID
import random
import json
import os
import asyncio
from datetime import datetime

MOOD_FILE = "azura_mood.json"
DELETE_AFTER = 15  # seconds

# =====================
# USER ID LOCKS (UPDATED)
# =====================
SAMI_ID  = 7188625657
JENNI_ID = 8251320278
FAIRY_ID = 8183832024

# =====================
# STRINGS
# =====================
SAMI_MSGS = [
    "💖 You’re not just cute… you’re comfort.",
    "🌸 He smiles whenever you appear.",
    "🤍 You’re his safest place.",
    "✨ Cutie with the calmest vibe.",
    "🌙 You make things lighter without trying.",
    "💫 His favourite kind of presence.",
    "🫶 You matter more than you know.",
    "🌷 Soft hearts recognize each other.",
    "💛 You’re special in quiet ways.",
    "🐻 His most loved friend here."
]

FAIRY_MSGS = [
    "🧚‍♀️ Loving you quietly is still loving.",
    "💭 Some feelings are meant to stay gentle.",
    "🌙 He loves you more than words dare.",
    "💫 You’re his favourite secret.",
    "🤍 If love had a face, it’d look like you.",
    "✨ You don’t know… but you’re everything.",
    "🌌 He hides it well, but not from Azura.",
    "💖 You live in his unsent thoughts.",
    "🫶 Some loves don’t ask to be known.",
    "🌷 You’re his unspoken wish."
]

JENNI_MSGS = [
    "🌟 You’re his constant.",
    "🤝 The friend he trusts blindly.",
    "💛 Closest souls don’t need labels.",
    "🌙 You’ve seen sides others haven’t.",
    "✨ His strongest friendship here.",
    "🫶 Best friends feel like home.",
    "🌸 Loyalty looks like you.",
    "💫 You stand where others fade.",
    "🤍 His safest friend.",
    "🐾 Always there, always real."
]

AMAN_MSGS = [
    "🧪 Aman test mode active.",
    "⚙️ Testing looks good so far.",
    "✅ Command received successfully.",
    "🛠 Azura responding as expected.",
    "✨ All systems feel stable.",
]

# =====================
# MOOD HANDLING
# =====================
def load_mood():
    if os.path.exists(MOOD_FILE):
        return json.load(open(MOOD_FILE))
    return {"mood": "calm"}

def save_mood(mood):
    with open(MOOD_FILE, "w") as f:
        json.dump({"mood": mood}, f, indent=2)

def mood_prefix():
    mood = load_mood().get("mood", "calm")
    return {
        "calm": "🌙",
        "happy": "✨",
        "sad": "🤍",
        "romantic": "💖",
    }.get(mood, "🌙")

async def auto_delete(msg):
    await asyncio.sleep(DELETE_AFTER)
    try:
        await msg.delete()
    except:
        pass

# =====================
# PLUGIN (DM ONLY)
# =====================
def setup(client):

    @client.on(events.NewMessage(incoming=True))
    async def azura_special(event):

        # 🔒 DM ONLY
        if not event.is_private:
            return

        if not event.text:
            return

        uid = event.sender_id
        text = event.raw_text.lower().strip()
        prefix = mood_prefix()

        # -----------------
        # SAMI
        # -----------------
        if text == ".sami" and uid == SAMI_ID:
            msg = await event.reply(prefix + " " + random.choice(SAMI_MSGS))
            asyncio.create_task(auto_delete(msg))
            return

        # -----------------
        # FAIRY
        # -----------------
        if text == ".fairy" and uid == FAIRY_ID:
            msg = await event.reply(prefix + " " + random.choice(FAIRY_MSGS))
            asyncio.create_task(auto_delete(msg))
            return

        # -----------------
        # JENNI
        # -----------------
        if text == ".jenni" and uid == JENNI_ID:
            msg = await event.reply(prefix + " " + random.choice(JENNI_MSGS))
            asyncio.create_task(auto_delete(msg))
            return

        # -----------------
        # AMAN (TESTING)
        # -----------------
        if text == ".aman" and uid == OWNER_ID:
            msg = await event.reply(prefix + " " + random.choice(AMAN_MSGS))
            asyncio.create_task(auto_delete(msg))
            return

        # -----------------
        # RATE AZURA
        # -----------------
        if text == "rate azura":
            rating = random.randint(1, 10)
            msg = await event.reply(f"{prefix} Azura Rating: **{rating}/10** 💫")
            asyncio.create_task(auto_delete(msg))

            await client.send_message(
                "me",
                f"⭐ Azura rated {rating}/10\nBy: `{uid}`\nTime: {datetime.now()}"
            )
            return

        # -----------------
        # SET MOOD
        # -----------------
        if text.startswith(".mood ") and uid == OWNER_ID:
            mood = text.split(" ", 1)[1].strip()
            save_mood(mood)
            msg = await event.reply(f"{prefix} Mood set to **{mood}**")
            asyncio.create_task(auto_delete(msg))
            return
