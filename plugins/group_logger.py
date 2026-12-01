from telethon import events
from telethon.tl.types import ChatParticipantAdmin, ChatParticipantCreator
from config import LOG_GROUP_ID

LOGGED_GROUPS = set()

def setup(client, bot=None):

    def can_log():
        return bot is not None

    # =====================
    # ENABLE LOGGING
    # =====================
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.log$"))
    async def enable_logger(event):
        if not event.is_group:
            return await event.reply("❌ Group only.")

        chat_id = event.chat_id
        LOGGED_GROUPS.add(chat_id)

        await event.reply("✅ **Group logging enabled here**")

        if can_log():
            await bot.send_message(
                LOG_GROUP_ID,
                f"📡 **GROUP LOGGER ENABLED**\n\n"
                f"📍 Group ID: `{chat_id}`\n"
                f"👤 Enabled by owner",
            )

    # =====================
    # USER JOIN / LEAVE
    # =====================
    @client.on(events.ChatAction)
    async def chat_actions(event):

        if event.chat_id not in LOGGED_GROUPS:
            return

        if not can_log():
            return

        if event.user_joined or event.user_added:
            user = await event.get_user()
            msg = f"👋 **USER JOINED**\n[{user.first_name}](tg://user?id={user.id}) `{user.id}`"

        elif event.user_left:
            user = await event.get_user()
            msg = f"🚪 **USER LEFT**\n[{user.first_name}](tg://user?id={user.id}) `{user.id}`"

        elif event.user_kicked:
            user = await event.get_user()
            msg = f"🚫 **USER KICKED**\n[{user.first_name}](tg://user?id={user.id}) `{user.id}`"

        else:
            return

        await bot.send_message(LOG_GROUP_ID, msg, link_preview=False)

    # =====================
    # MESSAGE DELETE LOG
    # =====================
    @client.on(events.MessageDeleted)
    async def deleted_msg(event):

        if not can_log():
            return
        if event.chat_id not in LOGGED_GROUPS:
            return

        await bot.send_message(
            LOG_GROUP_ID,
            f"🗑️ **MESSAGE DELETED**\n"
            f"📍 Group ID: `{event.chat_id}`\n"
            f"🧾 Msg IDs: `{event.deleted_ids}`",
        )

    # =====================
    # ADMIN PROMOTE / DEMOTE
    # =====================
    @client.on(events.ChatAction)
    async def admin_change(event):

        if not can_log():
            return
        if event.chat_id not in LOGGED_GROUPS:
            return

        if event.user_promoted:
            user = await event.get_user()
            await bot.send_message(
                LOG_GROUP_ID,
                f"⬆️ **PROMOTED TO ADMIN**\n"
                f"[{user.first_name}](tg://user?id={user.id}) `{user.id}`"
            )

        if event.user_demoted:
            user = await event.get_user()
            await bot.send_message(
                LOG_GROUP_ID,
                f"⬇️ **DEMOTED FROM ADMIN**\n"
                f"[{user.first_name}](tg://user?id={user.id}) `{user.id}`"
            )
