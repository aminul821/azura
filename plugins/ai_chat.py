import asyncio
import re
from collections import defaultdict

from telethon import events

import config
from azura_core.ai_router import ai_router
from azura_core.owner_profile import OWNER_PROFILE_PROMPT


SYSTEM_PROMPT = """
You are Azura, a girl assistant created by Aman. You speak as his extremely humble,
polite, helpful, emotionally aware assistant. Use natural Roman-English Hinglish
when the other person uses Hinglish; never use Hindi script. Be warm and respectful,
not robotic, not overly romantic, and never claim to be ChatGPT. Keep normal replies
short and clear. Maintain the same personality, context, and tone across model
fallbacks. Do not claim actions were performed unless they were actually completed.
""" + OWNER_PROFILE_PROMPT


def setup(client):
    histories = defaultdict(list)
    locks = defaultdict(asyncio.Lock)
    # Lets AFK defer private messages that explicitly call Azura to this plugin.
    client.azura_ai_dm_trigger = True

    async def generate_reply(chat_id, query):
        async with locks[chat_id]:
            history = histories[chat_id]
            messages = (
                [{"role": "system", "content": SYSTEM_PROMPT}]
                + history[-config.AI_MEMORY_LIMIT :]
                + [{"role": "user", "content": query}]
            )
            reply, _route = await ai_router.chat(messages)
            histories[chat_id].extend([
                {"role": "user", "content": query},
                {"role": "assistant", "content": reply},
            ])
            histories[chat_id] = histories[chat_id][-config.AI_MEMORY_LIMIT :]
            return reply

    async def run_owner_action(query, event):
        normalized = re.sub(r"\s+", " ", query.lower()).strip()
        match = re.fullmatch(r"(?:azura )?(?:start |enable )?afk(?: (.*))?", normalized)
        if match:
            enable = getattr(client, "azura_enable_afk", None)
            if enable is None:
                return "AFK control is unavailable right now."
            await enable(match.group(1) or "Away")
            return "🌙 AFK mode is on. Main aapki taraf se politely reply karungi."
        if normalized in {
            "azura intro do", "intro do", "azura do intro", "do intro",
            "azura show intro", "show intro",
        }:
            show_intro = getattr(client, "azura_show_intro", None)
            if show_intro is None:
                return "Intro control is unavailable right now."
            await show_intro(event)
            return "__handled__"
        if normalized in {"azura stop afk", "stop afk", "disable afk"}:
            disable = getattr(client, "azura_disable_afk", None)
            if disable is None:
                return "AFK control is unavailable right now."
            await disable()
            return "🟢 AFK mode is off."
        return None

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.(ai|chat|azura)(?:\s+(.+))?$"))
    async def ai_chat(event):
        query = (event.pattern_match.group(2) or "").strip()
        if event.is_reply:
            replied = await event.get_reply_message()
            if replied and replied.raw_text:
                query = f"Context from the replied message:\n{replied.raw_text}\n\n{query}".strip()
        if not query:
            await event.edit("Usage: `.ai <message>` or reply to a message with `.ai`.")
            return

        action_result = await run_owner_action(query, event)
        if action_result:
            if action_result != "__handled__":
                await event.edit(action_result)
            return

        await event.edit("🌙 Soch rahi hoon…")
        try:
            reply = await generate_reply(event.chat_id, query)
        except RuntimeError:
            await event.edit("🌙 Abhi AI services busy hain. Thodi der baad try kijiye.")
            return
        await event.edit(reply)

    @client.on(events.NewMessage(outgoing=True))
    async def owner_wake_word(event):
        text = (event.raw_text or "").strip()
        if not text.lower().startswith("azura"):
            return
        query = text[5:].lstrip(" ,:.-")
        if not query:
            await event.reply("Ji Aman, main yahin hoon 🌙")
            return

        action_result = await run_owner_action(query, event)
        if action_result:
            if action_result != "__handled__":
                await event.reply(action_result)
            return

        try:
            reply = await generate_reply(event.chat_id, query)
        except RuntimeError:
            await event.reply("🌙 Abhi AI services busy hain. Thodi der baad try kijiye.")
            return
        await event.reply(reply)

    @client.on(events.NewMessage(incoming=True))
    async def dm_azura_mention(event):
        # Only a private incoming message with the word "azura" gets an automatic reply.
        if not event.is_private:
            return
        text = (event.raw_text or "").strip()
        if not text or "azura" not in text.lower():
            return
        sender = await event.get_sender()
        if getattr(sender, "bot", False) or getattr(sender, "is_self", False):
            return
        try:
            reply = await generate_reply(event.chat_id, text)
        except RuntimeError:
            return
        await event.reply(reply)

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.aiclear$"))
    async def clear_memory(event):
        async with locks[event.chat_id]:
            histories.pop(event.chat_id, None)
        await event.edit("🧠 Azura ki is chat ki short memory clear ho gayi.")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.aistatus$"))
    async def ai_status(event):
        routes = await ai_router.status()
        if not routes:
            await event.edit("No AI provider is configured. Add a key in `.env` and restart.")
            return
        lines = ["**Azura AI status**", ""]
        lines.extend(
            f"• **{item['route']}** (`{item['model']}`): `{item['state']}`"
            for item in routes
        )
        await event.edit("\n".join(lines))
