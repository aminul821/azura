from telethon import events
from telethon.tl.functions.channels import EditBannedRequest, EditAdminRequest
from telethon.tl.functions.messages import UpdatePinnedMessageRequest
from telethon.tl.types import ChatBannedRights, ChatAdminRights
from datetime import datetime, timedelta

from config import ASSISTANT_NAME


# =====================
# RIGHTS (FIXED)
# =====================
BAN_RIGHTS = ChatBannedRights(
    until_date=None,
    view_messages=True
)

MUTE_RIGHTS = ChatBannedRights(
    until_date=None,
    send_messages=True,
    send_media=True,
    send_stickers=True,
    send_gifs=True,
    send_games=True,
    send_inline=True,
    embed_links=True
)

UNMUTE_RIGHTS = ChatBannedRights(until_date=None)

ADMIN_RIGHTS = ChatAdminRights(
    add_admins=False,
    invite_users=True,
    change_info=False,
    ban_users=True,
    delete_messages=True,
    pin_messages=True,
    manage_call=True
)


def parse_time(t):
    unit = t[-1]
    value = int(t[:-1])
    if unit == "m":
        return timedelta(minutes=value)
    if unit == "h":
        return timedelta(hours=value)
    if unit == "d":
        return timedelta(days=value)
    return None


def mention(user):
    return f"[{user.first_name}](tg://user?id={user.id})"


async def is_admin(client, chat_id, user_id):
    try:
        perms = await client.get_permissions(chat_id, user_id)
        return perms.is_admin
    except Exception:
        return False


async def admin_blocked(event, user):
    await event.delete()
    await event.client.send_message(
        event.chat_id,
        f"🌸 **Gentle Reminder**\n\n"
        f"{mention(user)} is an **admin** here.\n"
        f"I can’t take action on them 💖",
        parse_mode="md"
    )


def setup(client):

    # BAN
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.ban$"))
    async def ban_cmd(event):
        if not event.reply_to_msg_id:
            return

        reply = await event.get_reply_message()
        user = reply.sender

        if await is_admin(client, event.chat_id, user.id):
            return await admin_blocked(event, user)

        await client(EditBannedRequest(event.chat_id, user.id, BAN_RIGHTS))
        await event.delete()

        await client.send_message(
            event.chat_id,
            f"🚫 **User Banned**\n\n{mention(user)} was removed by **Azura**.",
            parse_mode="md"
        )

    # UNBAN
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.unban$"))
    async def unban_cmd(event):
        if not event.reply_to_msg_id:
            return

        reply = await event.get_reply_message()
        user = reply.sender

        await client(EditBannedRequest(event.chat_id, user.id, UNMUTE_RIGHTS))
        await event.delete()

        await client.send_message(
            event.chat_id,
            f"♻️ **User Unbanned**\n\n{mention(user)} is welcome back 🌸",
            parse_mode="md"
        )

    # MUTE
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.mute$"))
    async def mute_cmd(event):
        if not event.reply_to_msg_id:
            return

        reply = await event.get_reply_message()
        user = reply.sender

        if await is_admin(client, event.chat_id, user.id):
            return await admin_blocked(event, user)

        await client(EditBannedRequest(event.chat_id, user.id, MUTE_RIGHTS))
        await event.delete()

        await client.send_message(
            event.chat_id,
            f"🔇 **User Muted**\n\n{mention(user)} has been silenced by **Azura**.",
            parse_mode="md"
        )

    # UNMUTE
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.unmute$"))
    async def unmute_cmd(event):
        if not event.reply_to_msg_id:
            return

        reply = await event.get_reply_message()
        user = reply.sender

        await client(EditBannedRequest(event.chat_id, user.id, UNMUTE_RIGHTS))
        await event.delete()

        await client.send_message(
            event.chat_id,
            f"🔊 **User Unmuted**\n\n{mention(user)} can speak again 💬",
            parse_mode="md"
        )

    # TMUTE
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.tmute (\d+[mhd])$"))
    async def tmute_cmd(event):
        if not event.reply_to_msg_id:
            return

        reply = await event.get_reply_message()
        user = reply.sender

        if await is_admin(client, event.chat_id, user.id):
            return await admin_blocked(event, user)

        duration = parse_time(event.pattern_match.group(1))
        until = datetime.utcnow() + duration

        rights = ChatBannedRights(
            until_date=until,
            send_messages=True,
            send_media=True,
            send_stickers=True,
            send_gifs=True,
            send_games=True,
            send_inline=True,
            embed_links=True
        )

        await client(EditBannedRequest(event.chat_id, user.id, rights))
        await event.delete()

        await client.send_message(
            event.chat_id,
            f"⏳ **Temporarily Muted**\n\n"
            f"{mention(user)} muted for `{event.pattern_match.group(1)}` ⏰",
            parse_mode="md"
        )

    # PROMOTE
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.promote$"))
    async def promote_cmd(event):
        if not event.reply_to_msg_id:
            return

        reply = await event.get_reply_message()
        user = reply.sender

        await client(EditAdminRequest(
            event.chat_id,
            user.id,
            ADMIN_RIGHTS,
            rank="Admin"
        ))

        await event.delete()
        await client.send_message(
            event.chat_id,
            f"👑 **Promotion Granted**\n\n"
            f"{mention(user)} is now an admin ✨",
            parse_mode="md"
        )

    # DEMOTE
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.demote$"))
    async def demote_cmd(event):
        if not event.reply_to_msg_id:
            return

        reply = await event.get_reply_message()
        user = reply.sender

        await client(EditAdminRequest(
            event.chat_id,
            user.id,
            ChatAdminRights(),
            rank=""
        ))

        await event.delete()
        await client.send_message(
            event.chat_id,
            f"⬇️ **Admin Demoted**\n\n"
            f"{mention(user)} is now a normal member.",
            parse_mode="md"
        )

    # PIN
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.pin$"))
    async def pin_cmd(event):
        if not event.reply_to_msg_id:
            return

        await client(UpdatePinnedMessageRequest(
            peer=event.chat_id,
            id=event.reply_to_msg_id,
            silent=True
        ))

        await event.delete()
        await client.send_message(
            event.chat_id,
            f"📌 **Message Pinned**\n\nPinned quietly by **Azura**."
        )
