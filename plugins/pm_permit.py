from telethon import events
from telethon.tl.functions.contacts import BlockRequest
from asyncio import sleep

from storage import (
    is_allowed,
    allow_user,
    disallow_user,
    get_warns,
    set_warns,
    clear_warns,
    get_gif
)
from config import ASSISTANT_NAME

# =====================
# CONFIG
# =====================
MAX_WARNS = 5

# runtime message tracker (ONLY for deleting old warn msg)
ACTIVE_WARN_MSG = {}

def setup(client):

    # =====================
    # PM HANDLER
    # =====================
    @client.on(events.NewMessage(incoming=True))
    async def pm_handler(event):

        # ONLY private chats
        if not event.is_private:
            return

        sender = await event.get_sender()

        # ignore bots & self
        if getattr(sender, "bot", False) or getattr(sender, "is_self", False):
            return

        # 🔐 HARD STOP if approved
        if is_allowed(sender.id):
            return

        # =====================
        # WARNING LOGIC
        # =====================
        warns = get_warns(sender.id) + 1
        set_warns(sender.id, warns)

        # delete previous warning message (ONLY ONE EXISTS)
        old_msg = ACTIVE_WARN_MSG.get(sender.id)
        if old_msg:
            try:
                await old_msg.delete()
            except Exception:
                pass

        text = (
            f"⚠️ **PM Warning {warns}/{MAX_WARNS}**\n\n"
            f"I am **{ASSISTANT_NAME}**, personal assistant.\n"
            f"Please wait until my owner approves your PM.\n\n"
            f"Further messages may lead to block."
        )

        gif = get_gif("pm")

        try:
            if gif:
                msg = await client.send_file(sender.id, gif, caption=text)
            else:
                msg = await client.send_message(sender.id, text)
        except Exception:
            msg = await client.send_message(sender.id, text)

        ACTIVE_WARN_MSG[sender.id] = msg

        # =====================
        # AUTO BLOCK (FIXED)
        # =====================
        if warns >= MAX_WARNS:
            try:
                block_text = (
                    f"⛔ **You have been blocked**\n\n"
                    f"You ignored multiple warnings.\n"
                    f"PM access is now permanently closed.\n\n"
                    f"— {ASSISTANT_NAME}"
                )

                await client.send_message(sender.id, block_text)
                await sleep(1)  # ensure delivery

                await client(BlockRequest(sender.id))

            except Exception:
                pass

            clear_warns(sender.id)
            ACTIVE_WARN_MSG.pop(sender.id, None)

    # =====================
    # ALLOW (.a / .allow)
    # =====================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.(a|allow)$"))
    async def allow_cmd(event):

        if not event.is_private:
            return

        user = await event.get_chat()

        # approve
        allow_user(user.id)

        # clear ALL warns (persistent + runtime)
        clear_warns(user.id)
        old_msg = ACTIVE_WARN_MSG.pop(user.id, None)
        if old_msg:
            try:
                await old_msg.delete()
            except Exception:
                pass

        await event.delete()

        msg = await client.send_message(
            user.id,
            f"✅ **PM Approved**\n\n"
            f"You may now message freely.\n\n"
            f"— {ASSISTANT_NAME}"
        )

        # auto delete approval msg
        await sleep(10)
        try:
            await msg.delete()
        except Exception:
            pass

    # =====================
    # DISALLOW (.da / .disallow)
    # =====================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.(da|disallow)$"))
    async def disallow_cmd(event):

        if not event.is_private:
            return

        user = await event.get_chat()

        disallow_user(user.id)
        clear_warns(user.id)

        old_msg = ACTIVE_WARN_MSG.pop(user.id, None)
        if old_msg:
            try:
                await old_msg.delete()
            except Exception:
                pass

        await event.delete()

        await client.send_message(
            user.id,
            f"❌ **PM Access Revoked**\n\n"
            f"You are no longer allowed to PM.\n\n"
            f"— {ASSISTANT_NAME}"
        )
