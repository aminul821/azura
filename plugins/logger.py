import logging
import os
import tempfile

from telethon import events, Button
from config import LOG_GROUP_ID

DM_TRACK = {}
LOG = logging.getLogger("Azura")


def profile_url(user):
    username = getattr(user, "username", None)
    if username:
        return f"https://t.me/{username}"
    return f"tg://user?id={user.id}"


def setup(client, bot):

    # =========================
    # DM LOGGER
    # =========================
    @client.on(events.NewMessage(incoming=True))
    async def dm_logger(event):

        if not event.is_private:
            return

        if event.chat_id == LOG_GROUP_ID:
            return

        sender = await event.get_sender()

        if getattr(sender, "bot", False) or getattr(sender, "is_self", False):
            return

        DM_TRACK[event.id] = sender.id
        text = event.raw_text or ""

        caption = (
            f"📩 **New DM**\n\n"
            f"🤖 Account: {client.name}\n\n"
            f"👤 {sender.first_name}\n"
            f"🆔 `{sender.id}`\n"
            f"🆔 MsgID: `{event.id}`\n\n"
            f"{text[:3000]}"
        )

        buttons = [[
            Button.url("👤 Profile", profile_url(sender))
        ]]

        if event.media:
            temp_path = None
            try:
                suffix = event.file.ext if event.file and event.file.ext else ".bin"
                with tempfile.NamedTemporaryFile(
                    prefix="azura-dm-",
                    suffix=suffix,
                    delete=False,
                ) as temp_file:
                    temp_path = temp_file.name

                downloaded_path = await client.download_media(
                    event.message,
                    file=temp_path,
                )
                if not downloaded_path:
                    raise RuntimeError("Telethon returned no file for incoming DM media.")

                await bot.send_file(
                    LOG_GROUP_ID,
                    downloaded_path,
                    caption=caption,
                    buttons=buttons,
                )
            except Exception:
                LOG.exception(
                    "Could not copy incoming DM media for account %s, message %s.",
                    client.name,
                    event.id,
                )
                await bot.send_message(
                    LOG_GROUP_ID,
                    caption + "\n\n⚠️ Media attachment could not be copied.",
                    buttons=buttons,
                )
            finally:
                if temp_path and os.path.exists(temp_path):
                    os.remove(temp_path)
        else:
            await bot.send_message(
                LOG_GROUP_ID,
                caption,
                buttons=buttons
            )

    # =========================
    # DM DELETE LOGGER
    # =========================
    @client.on(events.MessageDeleted)
    async def dm_delete_logger(event):

        for msg_id in event.deleted_ids:
            if msg_id not in DM_TRACK:
                continue

            user_id = DM_TRACK.pop(msg_id)

            await bot.send_message(
                LOG_GROUP_ID,
                f"🗑 **DM Deleted**  `#DELETED`\n\n"
                f"🤖 Account: {client.name}\n\n"
                f"👤 User ID: `{user_id}`\n"
                f"🆔 MsgID: `{msg_id}`"
            )

    # =========================
    # TAG LOGGER
    # =========================
    @client.on(events.NewMessage())
    async def tag_logger(event):

        if event.is_private:
            return

        if event.chat_id == LOG_GROUP_ID:
            return

        if event.out:
            return

        sender = await event.get_sender()

        if getattr(sender, "bot", False):
            return

        if not event.message.mentioned:
            return

        chat = await event.get_chat()

        msg_link = None
        try:
            if str(event.chat_id).startswith("-100"):
                msg_link = f"https://t.me/c/{str(event.chat_id)[4:]}/{event.id}"
        except Exception:
            pass

        caption = (
            f"🏷 **You Were Tagged**\n\n"
            f"🤖 Account: {client.name}\n\n"
            f"👥 Group: {chat.title}\n"
            f"👤 From: {sender.first_name}\n"
            f"🆔 `{sender.id}`\n\n"
            f"{event.raw_text[:3000]}"
        )

        buttons = [[
            Button.url("👤 Profile", profile_url(sender))
        ]]

        if msg_link:
            buttons[0].append(Button.url("🔗 Message", msg_link))

        await bot.send_message(
            LOG_GROUP_ID,
            caption,
            buttons=buttons
        )
