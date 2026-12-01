from telethon import events
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import User

from config import ASSISTANT_NAME

SANGMATA_BOT = "SangMata_bot"


# =====================
# TARGET RESOLVER
# =====================
async def get_target(client, event):
    if event.reply_to_msg_id:
        reply = await event.get_reply_message()
        return await client.get_entity(reply.sender_id)

    arg = event.pattern_match.group(1)
    if arg:
        return await client.get_entity(arg.strip())

    if event.is_private:
        return await client.get_entity(event.chat_id)

    return await client.get_entity(event.sender_id)


# =====================
# INFO BUILDER
# =====================
async def build_info(client, user):
    if not isinstance(user, User):
        return "❌ This command works only on **Telegram users**."

    full = await client(GetFullUserRequest(user.id))

    flags = []
    if user.bot:
        flags.append("🤖 Bot")
    if user.verified:
        flags.append("✅ Verified")
    if user.scam:
        flags.append("⚠️ Scam")
    if user.fake:
        flags.append("⚠️ Fake")

    flag_text = ", ".join(flags) if flags else "None"

    bio = None
    if hasattr(full, "full_user") and full.full_user:
        bio = full.full_user.about

    text = (
        f"👤 **User Information**\n\n"
        f"• **Name:** {user.first_name or ''} {user.last_name or ''}\n"
        f"• **Username:** @{user.username if user.username else 'None'}\n"
        f"• **User ID:** `{user.id}`\n"
        f"• **Flags:** {flag_text}\n"
    )

    if bio:
        text += f"• **Bio:** {bio}\n"

    text += f"\n✨ Powered by **{ASSISTANT_NAME}**"
    return text


# =====================
# SETUP
# =====================
def setup(client):

    # -------- .id --------
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.id(?: |$)(.*)"))
    async def id_cmd(event):
        user = await get_target(client, event)

        if not isinstance(user, User):
            await event.edit("❌ This is not a user.")
            return

        await event.edit(
            f"🆔 **ID Information**\n\n"
            f"• **User ID:** `{user.id}`\n"
            f"• **Chat ID:** `{event.chat_id}`\n\n"
            f"✨ Powered by **{ASSISTANT_NAME}**"
        )

    # -------- .whois --------
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.whois(?: |$)(.*)"))
    async def whois_cmd(event):
        await event.delete()
        user = await get_target(client, event)
        text = await build_info(client, user)
        await client.send_message(event.chat_id, text)

    # -------- .profile / .info --------
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.(profile|info)(?: |$)(.*)"))
    async def profile_cmd(event):
        await event.delete()
        user = await get_target(client, event)
        text = await build_info(client, user)

        if not isinstance(user, User):
            await client.send_message(event.chat_id, text)
            return

        photos = await client.get_profile_photos(user, limit=1)

        if photos:
            await client.send_file(
                event.chat_id,
                photos[0],
                caption=text
            )
        else:
            await client.send_message(event.chat_id, text)

    # -------- .uname --------
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.uname(?: |$)(.*)"))
    async def uname_cmd(event):
        await event.delete()
        user = await get_target(client, event)

        if not isinstance(user, User):
            await client.send_message(event.chat_id, "❌ This is not a user.")
            return

        await client.send_message(
            event.chat_id,
            f"🔎 **Username History Lookup**\n\n"
            f"User ID: `{user.id}`\n\n"
            f"Forwarded to **@SangMata_bot**.\n"
            f"Please wait for reply.\n\n"
            f"✨ Powered by **{ASSISTANT_NAME}**"
        )

        await client.send_message(SANGMATA_BOT, str(user.id))
