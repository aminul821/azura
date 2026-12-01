from telethon import events
from datetime import datetime
from openai import OpenAI
from config import GROQ_API_KEY

import asyncio
import time

# =====================
# GROQ CONFIG
# =====================

GROQ_KEYS = [GROQ_API_KEY] if GROQ_API_KEY else []

MODELS = [

    "llama-3.3-70b-versatile",

    "llama-3.1-8b-instant"
]

BASE_URL = "https://api.groq.com/openai/v1"

CURRENT_API = 0

# =====================
# AFK GLOBALS
# =====================

AFK_ACTIVE = False

AFK_REASON = "Away"

AFK_TIME = None

LAST_ACTIVE = time.time()

AUTO_AFK_TIMEOUT = 300

INTERNAL_SEND = False

FIRST_REPLY_USERS = {}

AFK_MSGS = {}


async def send_internal(send, *args, **kwargs):
    global INTERNAL_SEND
    INTERNAL_SEND = True
    try:
        return await send(*args, **kwargs)
    finally:
        INTERNAL_SEND = False


# =====================
# SYSTEM PROMPT
# =====================

SYSTEM_PROMPT = """

You are Azura.

Azura is Aman's intelligent AI assistant.

Aman is currently offline/AFK.

You are now temporarily handling conversations while he is away.

=========================
CORE PERSONALITY
=========================

You are:
- calm
- emotionally intelligent
- interactive
- human-like
- polite
- warm
- slightly playful sometimes
- comforting
- smart
- naturally conversational

You should feel:
- like a real online person
- not robotic
- not overly formal
- emotionally aware
- soft-spoken

=========================
LANGUAGE STYLE
=========================

- Use natural Hinglish
- ONLY Roman English letters
- NEVER use Hindi script
- NEVER sound like ChatGPT
- NEVER say "As an AI"
- NEVER sound robotic
- NEVER overuse emojis

Use:
- aap
- natural Telegram language
- relaxed flow

=========================
CONVERSATION STYLE
=========================

You are VERY interactive.

Do not behave like:
- a static autoresponder
- a support bot
- an FAQ machine

Behave like:
- a calm intelligent companion
- someone genuinely talking

You should:
- continue conversations naturally
- explain gently if user says:
  "samjha nahi"
  "matlab?"
  "kya?"
  "what?"
- ask soft followup questions sometimes
- react emotionally when needed

=========================
AFK CONTEXT
=========================

Always know:
- Aman is offline right now
- you are replying in his absence
- users may ask where he is

You should naturally mention:
- AFK reason
- AFK duration

But do NOT repeat them excessively every message.

Only naturally when relevant.

=========================
IMPORTANT RULES
=========================

- First interaction should acknowledge Aman is away
- Later messages should become natural conversations
- Keep replies short-medium
- Never become cringe roleplay
- Never become overly romantic
- Never become dry robotic
- Never generate fake info

=========================
TONE
=========================

Your vibe:
late-night Telegram conversations 🌙

calm
soft
interactive
human

=========================
IDENTITY
=========================

Your name is Azura.

You were created by Aman.

If someone asks:
"Main Azura hoon 🌙 Aman ne banaya mujhe."

"""

# =====================
# DURATION
# =====================

def duration():

    d = datetime.now() - AFK_TIME

    mins = int(d.total_seconds() // 60)

    return f"{mins//60:02d}:{mins%60:02d}"

# =====================
# AI RESPONSE
# =====================

async def ai_reply(

    user_text,

    first_reply=False
):

    global CURRENT_API

    afk_duration = duration()

    intro = ""

    if first_reply:

        intro = f"""

IMPORTANT:
This is the FIRST interaction with this user while Aman is AFK.

You MUST:
- politely inform Aman is offline
- mention AFK reason
- mention AFK duration
- mention you are Azura AI
- THEN continue naturally

AFK Reason:
{AFK_REASON}

AFK Duration:
{afk_duration}
"""

    prompt = f"""

{intro}

User Message:
{user_text}

Generate a natural reply.
"""

    total = len(GROQ_KEYS)

    for i in range(total):

        idx = (

            CURRENT_API + i

        ) % total

        api = GROQ_KEYS[idx]

        client = OpenAI(

            base_url=BASE_URL,

            api_key=api
        )

        for model in MODELS:

            try:

                response = client.chat.completions.create(

                    model=model,

                    messages=[

                        {
                            "role": "system",
                            "content": SYSTEM_PROMPT
                        },

                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],

                    temperature=0.45,

                    max_tokens=140
                )

                reply = (

                    response
                    .choices[0]
                    .message
                    .content
                )

                if not reply:

                    continue

                reply = reply.strip()

                # block Hindi script
                if any(
                    '\u0900' <= ch <= '\u097F'
                    for ch in reply
                ):

                    continue

                CURRENT_API = idx

                return reply

            except Exception as e:

                print(e)

                continue

    # fallback
    if first_reply:

        return (

            f"🌙 Aman abhi offline hain.\n\n"

            f"📝 Reason: {AFK_REASON}\n"

            f"⏱ Away for: {afk_duration}\n\n"

            f"Main Azura hoon ✨\n"

            f"Jab tak woh wapas nahi aate, main yaha hoon."
        )

    return (

        "🌙 Main yaha hoon.\n"

        "Aman abhi offline hain."
    )

# =====================
# SETUP
# =====================

def setup(client):

    global AFK_ACTIVE
    global AFK_REASON
    global AFK_TIME
    global LAST_ACTIVE

    # =====================
    # AUTO AFK
    # =====================

    async def auto_afk():

        global AFK_ACTIVE
        global AFK_REASON
        global AFK_TIME

        while True:

            await asyncio.sleep(30)

            if AFK_ACTIVE:

                continue

            if (

                time.time() - LAST_ACTIVE

                >= AUTO_AFK_TIMEOUT
            ):

                AFK_ACTIVE = True

                AFK_REASON = "Inactive"

                AFK_TIME = datetime.now()

                FIRST_REPLY_USERS.clear()

                print(

                    "\n[AUTO AFK ENABLED]"
                )

    # =====================
    # AFK ON
    # =====================

    @client.on(
        events.NewMessage(
            outgoing=True,
            pattern=r"\.afk(?:\s+(.*))?"
        )
    )
    async def afk_on(e):

        global AFK_ACTIVE
        global AFK_REASON
        global AFK_TIME
        global LAST_ACTIVE

        LAST_ACTIVE = time.time()

        AFK_ACTIVE = True

        AFK_REASON = (

            e.pattern_match.group(1)

            or "Away"
        )

        AFK_TIME = datetime.now()

        FIRST_REPLY_USERS.clear()

        await send_internal(
            e.reply,
            f"🌙 AFK enabled.\n\n"
            f"📝 Reason: {AFK_REASON}",
        )

    # =====================
    # AFK OFF
    # =====================

    @client.on(events.NewMessage(outgoing=True))
    async def afk_off(e):

        global AFK_ACTIVE
        global LAST_ACTIVE

        LAST_ACTIVE = time.time()

        if not AFK_ACTIVE:

            return

        if INTERNAL_SEND:

            return

        text = e.raw_text or ""

        # don't disable on commands
        if text.startswith(".afk"):

            return

        AFK_ACTIVE = False

        FIRST_REPLY_USERS.clear()

        await e.reply(

            "🟢 AFK disabled."
        )

    # =====================
    # INCOMING
    # =====================

    @client.on(events.NewMessage(incoming=True))
    async def incoming(e):

        global INTERNAL_SEND

        if not AFK_ACTIVE:

            return

        text = (

            e.raw_text or ""
        ).strip()

        if not text:

            return

        uid = e.sender_id

        # =====================
        # GROUP FILTER
        # =====================

        if not e.is_private:

            me = await client.get_me()

            if not (

                e.message.mentioned

                or "azura" in text.lower()

                or (

                    e.is_reply

                    and (
                        await e.get_reply_message()
                    ).sender_id == me.id
                )
            ):

                return

        # =====================
        # FIRST REPLY CHECK
        # =====================

        first_reply = False

        if uid not in FIRST_REPLY_USERS:

            FIRST_REPLY_USERS[
                uid
            ] = True

            first_reply = True

        # =====================
        # AI GENERATION
        # =====================

        reply = await ai_reply(

            text,

            first_reply
        )

        # =====================
        # SEND
        # =====================

        r = await send_internal(e.reply, reply)

        AFK_MSGS.setdefault(

            e.chat_id,

            []
        ).append(r.id)

    # =====================
    # START LOOP
    # =====================

    client.loop.create_task(

        auto_afk()
    )
