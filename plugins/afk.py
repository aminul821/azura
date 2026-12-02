import asyncio
import time
from datetime import datetime

from openai import OpenAI
from telethon import events

from config import GROQ_API_KEY


GROQ_KEYS = [GROQ_API_KEY] if GROQ_API_KEY else []
MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
BASE_URL = "https://api.groq.com/openai/v1"
AUTO_AFK_TIMEOUT = 300

SYSTEM_PROMPT = """
You are Azura, Aman's intelligent AI assistant. Aman is currently offline/AFK
and you are temporarily handling conversations while he is away.

Use natural, polite Roman-English Hinglish. Keep replies short to medium,
warm and conversational. Do not use Hindi script, claim to be ChatGPT, invent
facts, or become overly romantic. On a first interaction, naturally mention
that Aman is away, the reason and the duration.
"""


def duration(afk_time):
    if afk_time is None:
        return "00:00"
    minutes = int((datetime.now() - afk_time).total_seconds() // 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def generate_completion(api_key, model, prompt):
    client = OpenAI(base_url=BASE_URL, api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.45,
        max_tokens=140,
    )
    return response.choices[0].message.content


def setup(client):
    # Every authorized user account receives an independent AFK state.
    afk_active = False
    afk_reason = "Away"
    afk_time = None
    last_active = time.time()
    first_reply_users = set()
    afk_messages = {}
    current_api = 0
    internal_send_count = 0
    internal_message_ids = set()
    state_lock = asyncio.Lock()

    async def send_internal(send, *args, **kwargs):
        nonlocal internal_send_count
        async with state_lock:
            internal_send_count += 1
        try:
            message = await send(*args, **kwargs)
            async with state_lock:
                internal_message_ids.add(message.id)
            return message
        finally:
            async with state_lock:
                internal_send_count -= 1

    def fallback(first_reply):
        if first_reply:
            return (
                "🌙 Aman abhi offline hain.\n\n"
                f"📝 Reason: {afk_reason}\n"
                f"⏱ Away for: {duration(afk_time)}\n\n"
                "Main Azura hoon ✨ Jab tak woh wapas nahi aate, main yaha hoon."
            )
        return "🌙 Main yaha hoon. Aman abhi offline hain."

    async def ai_reply(user_text, first_reply=False):
        nonlocal current_api
        if not GROQ_KEYS:
            return fallback(first_reply)

        intro = ""
        if first_reply:
            intro = (
                "This is the first interaction while Aman is AFK. "
                "Mention that he is away, the reason, and duration naturally.\n"
                f"AFK Reason: {afk_reason}\nAFK Duration: {duration(afk_time)}"
            )
        prompt = f"{intro}\n\nUser Message:\n{user_text}\n\nGenerate a natural reply."

        for offset in range(len(GROQ_KEYS)):
            api_index = (current_api + offset) % len(GROQ_KEYS)
            for model in MODELS:
                try:
                    # The OpenAI-compatible client is synchronous, so keep it off
                    # Telethon's event loop.
                    reply = await asyncio.to_thread(
                        generate_completion, GROQ_KEYS[api_index], model, prompt
                    )
                except Exception:
                    continue

                if not reply:
                    continue
                reply = reply.strip()
                if any("\u0900" <= char <= "\u097F" for char in reply):
                    continue
                current_api = api_index
                return reply

        return fallback(first_reply)

    async def auto_afk():
        nonlocal afk_active, afk_reason, afk_time
        while True:
            await asyncio.sleep(30)
            async with state_lock:
                if afk_active or time.time() - last_active < AUTO_AFK_TIMEOUT:
                    continue
                afk_active = True
                afk_reason = "Inactive"
                afk_time = datetime.now()
                first_reply_users.clear()

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.afk(?:\s+(.*))?"))
    async def afk_on(event):
        nonlocal afk_active, afk_reason, afk_time, last_active
        async with state_lock:
            last_active = time.time()
            afk_active = True
            afk_reason = event.pattern_match.group(1) or "Away"
            afk_time = datetime.now()
            first_reply_users.clear()

        await send_internal(
            event.reply,
            f"🌙 AFK enabled.\n\n📝 Reason: {afk_reason}",
        )

    @client.on(events.NewMessage(outgoing=True))
    async def afk_off(event):
        nonlocal afk_active, last_active
        text = event.raw_text or ""
        async with state_lock:
            last_active = time.time()
            if event.id in internal_message_ids:
                internal_message_ids.discard(event.id)
                return
            if not afk_active or internal_send_count or text.startswith(".afk"):
                return
            afk_active = False
            first_reply_users.clear()

        await event.reply("🟢 AFK disabled.")

    @client.on(events.NewMessage(incoming=True))
    async def incoming(event):
        nonlocal afk_active
        text = (event.raw_text or "").strip()
        if not text:
            return

        async with state_lock:
            if not afk_active:
                return

        if not event.is_private:
            me = await client.get_me()
            reply_to = await event.get_reply_message() if event.is_reply else None
            mentioned = event.message.mentioned or "azura" in text.lower()
            replies_to_me = reply_to is not None and reply_to.sender_id == me.id
            if not mentioned and not replies_to_me:
                return

        async with state_lock:
            first_reply = event.sender_id not in first_reply_users
            if first_reply:
                first_reply_users.add(event.sender_id)

        reply = await ai_reply(text, first_reply)
        sent = await send_internal(event.reply, reply)
        afk_messages.setdefault(event.chat_id, []).append(sent.id)

    client.loop.create_task(auto_afk())
