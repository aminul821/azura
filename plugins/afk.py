import asyncio
import time
from datetime import datetime

from telethon import events

import config
from azura_core.ai_router import ai_router
from azura_core.owner_profile import OWNER_PROFILE_PROMPT


AUTO_AFK_TIMEOUT = 300

SYSTEM_PROMPT = """
You are Azura, a girl assistant created by Aman. Aman is currently offline/AFK
and you are respectfully replying on his behalf. Be extremely humble, polite,
helpful, emotionally aware, and warm. Treat Aman with respect: refer to him as
Aman or "Aman bhai" only when it fits the chat's tone; never insult, diminish,
or impersonate him. When someone mentions Aman or replies to one of his
messages, understand that their message is directed at him even if they do not
say "Azura". If reply context is supplied, use it only to understand their
question; never reveal private information. Use natural Roman-English Hinglish
when appropriate. Do not use Hindi script, claim to be ChatGPT, invent facts,
or become overly romantic. Answer the actual topic helpfully: if the question is
clear, give a useful explanation or next step rather than only repeating the AFK
notice. Keep replies short to medium unless the user genuinely needs detail. On
a first interaction, naturally mention that Aman is away, the reason, and the
duration.
"""


def duration(afk_time):
    if afk_time is None:
        return "00:00"
    minutes = int((datetime.now() - afk_time).total_seconds() // 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def setup(client):
    # Every authorized user account receives an independent AFK state.
    afk_active = False
    afk_reason = "Away"
    afk_time = None
    last_active = time.time()
    first_reply_users = set()
    afk_messages = {}
    conversation_memory = {}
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

    async def ai_reply(chat_id, user_text, first_reply=False, context=""):
        intro = ""
        if first_reply:
            intro = (
                "This is the first interaction while Aman is AFK. "
                "Mention that he is away, the reason, and duration naturally.\n"
                f"AFK Reason: {afk_reason}\nAFK Duration: {duration(afk_time)}"
            )
        history = conversation_memory.setdefault(chat_id, [])
        afk_context = (
            f"Aman is currently AFK. AFK reason: {afk_reason}. "
            f"Time away so far: {duration(afk_time)}."
        )
        messages = (
            [{"role": "system", "content": SYSTEM_PROMPT}]
            + history[-config.AI_MEMORY_LIMIT :]
            + [{"role": "user", "content": f"{intro}\n\n{afk_context}\n\n{context}\n\nUser Message:\n{user_text}"}]
        )
        try:
            reply, _route = await ai_router.chat(
                messages, temperature=0.45, max_tokens=140
            )
        except RuntimeError:
            return fallback(first_reply)

        history.extend([
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": reply},
        ])
        conversation_memory[chat_id] = history[-config.AI_MEMORY_LIMIT :]
        return reply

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

    async def enable_afk(reason):
        nonlocal afk_active, afk_reason, afk_time, last_active
        async with state_lock:
            last_active = time.time()
            afk_active = True
            afk_reason = reason or "Away"
            afk_time = datetime.now()
            first_reply_users.clear()

    async def clear_afk_replies():
        async with state_lock:
            replies = dict(afk_messages)
            afk_messages.clear()

        async def delete_chat_replies(chat_id, message_ids):
            try:
                await client.delete_messages(chat_id, message_ids)
            except Exception:
                # The message may already be gone, or the chat may no longer permit deletion.
                pass

        await asyncio.gather(
            *(
                delete_chat_replies(chat_id, message_ids)
                for chat_id, message_ids in replies.items()
                if message_ids
            ),
            return_exceptions=True,
        )

    async def disable_afk():
        nonlocal afk_active, last_active
        async with state_lock:
            last_active = time.time()
            afk_active = False
            first_reply_users.clear()
        await clear_afk_replies()

    client.azura_enable_afk = enable_afk
    client.azura_disable_afk = disable_afk

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.afk(?:\s+(.*))?"))
    async def afk_on(event):
        nonlocal afk_active, afk_reason, afk_time, last_active
        await enable_afk(event.pattern_match.group(1) or "Away")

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
            if not afk_active or internal_send_count or text.lower().startswith(("azura", ".afk", ".ai", ".chat", ".azura", ".aistatus", ".aiclear")):
                return

        await disable_afk()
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

        if event.is_private and getattr(client, "azura_ai_dm_trigger", False) and "azura" in text.lower():
            return

        if not event.is_private:
            me = await client.get_me()
            reply_to = await event.get_reply_message() if event.is_reply else None
            mentioned = event.message.mentioned or "azura" in text.lower()
            replies_to_me = reply_to is not None and reply_to.sender_id == me.id
            if not mentioned and not replies_to_me:
                return

            triggers = []
            if mentioned:
                triggers.append("The sender directly mentioned Aman or Azura.")
            if replies_to_me:
                quoted = (reply_to.raw_text or "").strip()
                if quoted:
                    triggers.append(f"The sender is replying to Aman's message: {quoted[:800]}")
                else:
                    triggers.append("The sender is replying to Aman's message.")
            context = "\n".join(triggers)
        else:
            context = "This is a private message to Aman while he is AFK."

        async with state_lock:
            first_reply = event.sender_id not in first_reply_users
            if first_reply:
                first_reply_users.add(event.sender_id)

        reply = await ai_reply(event.chat_id, text, first_reply, context)
        sent = await send_internal(event.reply, reply)
        afk_messages.setdefault(event.chat_id, []).append(sent.id)

    client.loop.create_task(auto_afk())
