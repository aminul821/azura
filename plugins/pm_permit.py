import logging

from telethon import Button, events
from telethon.errors import RPCError
from telethon.tl.functions.contacts import BlockRequest, UnblockRequest

import config
from plugins.media_utils import resolve_saved_media
from storage import (
    allow_user,
    block_user,
    clear_warns,
    disallow_user,
    get_all_warns,
    get_approved_users,
    get_blocked_users,
    get_pm_max_warns,
    get_warns,
    is_allowed,
    is_blocked,
    set_pm_max_warns,
    set_warns,
    unblock_user,
)

LOG = logging.getLogger("Azura")
ACTIVE_WARN_MSG = {}
ACTIVE_CLIENTS = {}
BLOCKED_ON_ACCOUNT = {}
MAX_PM_WARN_LIMIT = 20


def setup(client, bot):
    account_name = getattr(client, "name", "user")
    ACTIVE_CLIENTS[account_name] = client

    async def resolve_target(event, value):
        if event.is_reply:
            replied = await event.get_reply_message()
            return await replied.get_sender()
        if value:
            return await client.get_entity(value.strip())
        if event.is_private:
            return await event.get_chat()
        return None

    async def send_warning(user_id, text):
        try:
            media = await resolve_saved_media(client, "pm")
            if media:
                return await client.send_file(user_id, media, caption=text)
        except Exception:
            LOG.exception("PM warning media could not be sent to %s.", user_id)
        return await client.send_message(user_id, text)

    async def log_pm(sender, warns, limit):
        buttons = [[
            Button.inline(
                "✅ Approve",
                data=f"pm:allow:{account_name}:{sender.id}".encode(),
            ),
            Button.inline(
                "⛔ Block",
                data=f"pm:block:{account_name}:{sender.id}".encode(),
            ),
        ]]
        await bot.send_message(
            config.LOG_GROUP_ID,
            "🔐 **PM Permit Request**\n\n"
            f"🤖 Account: `{account_name}`\n"
            f"👤 {sender.first_name or 'Unknown'}\n"
            f"🆔 `{sender.id}`\n"
            f"⚠️ Warnings: `{warns}/{limit}`",
            buttons=buttons,
        )

    async def block_sender(sender):
        block_user(sender.id)
        clear_warns(sender.id)
        blocked_accounts = BLOCKED_ON_ACCOUNT.setdefault(sender.id, set())
        if account_name in blocked_accounts:
            return True
        try:
            await client(BlockRequest(sender))
            blocked_accounts.add(account_name)
            return True
        except RPCError:
            LOG.exception(
                "Telegram block request failed for user %s on account %s.",
                sender.id,
                account_name,
            )
            return False

    async def unblock_from_all_accounts(user_id, preferred_name=None, preferred=None):
        unblocked_accounts = []
        failed_accounts = []
        for name, account_client in ACTIVE_CLIENTS.items():
            try:
                target = (
                    preferred
                    if name == preferred_name and preferred is not None
                    else await account_client.get_entity(user_id)
                )
                await account_client(UnblockRequest(target))
                BLOCKED_ON_ACCOUNT.get(user_id, set()).discard(name)
                unblocked_accounts.append(name)
            except (RPCError, ValueError):
                LOG.exception("Could not unblock user %s on account %s.", user_id, name)
                failed_accounts.append(name)
        return unblocked_accounts, failed_accounts

    async def handle_pm_action(event):
        if event.sender_id != config.OWNER_ID:
            await event.answer("Only the configured owner can use this.", alert=True)
            return

        action, account, user_id = event.pattern_match.groups()
        action = action.decode()
        account = account.decode()
        if account != account_name:
            return

        await event.answer("Processing PM request...")
        user_id = int(user_id)
        if action == "allow":
            try:
                target = await client.get_entity(user_id)
            except (RPCError, ValueError):
                LOG.exception("Could not resolve PM user %s for approval.", user_id)
                target = None
            unblocked_accounts, failed_accounts = await unblock_from_all_accounts(
                user_id,
                preferred_name=account_name,
                preferred=target,
            )
            allow_user(user_id)
            clear_warns(user_id)
            previous = ACTIVE_WARN_MSG.pop(user_id, None)
            if previous:
                try:
                    await previous.delete()
                except RPCError:
                    LOG.exception("Could not remove PM warning for %s.", user_id)
            try:
                await client.send_message(
                    user_id,
                    f"✅ PM access approved by {config.ASSISTANT_NAME}'s owner.",
                )
            except RPCError:
                LOG.exception("Could not notify approved user %s.", user_id)
            status = (
                f"✅ PM request from `{user_id}` approved. "
                f"Unblocked on `{', '.join(unblocked_accounts) or 'none'}`."
            )
            if failed_accounts:
                status += (
                    f" Telegram unblock failed on `{', '.join(failed_accounts)}`."
                )
            await event.edit(status)
            return

        try:
            target = await client.get_entity(user_id)
            blocked = await block_sender(target)
            if blocked:
                await event.edit(
                    f"⛔ User `{user_id}` added to the denylist and blocked on "
                    f"`{account_name}`."
                )
            else:
                await event.edit(
                    f"⚠️ User `{user_id}` is denylisted, but Telegram blocking failed "
                    f"on `{account_name}`. Check service logs."
                )
        except (RPCError, ValueError):
            block_user(user_id)
            clear_warns(user_id)
            LOG.exception("Telegram block request failed for user %s.", user_id)
            await event.edit(
                f"⚠️ User `{user_id}` is denylisted, but Telegram blocking failed "
                f"on `{account_name}`. Check service logs."
            )

    async def pm_handler(event):
        if not event.is_private:
            return

        sender = await event.get_sender()
        if getattr(sender, "bot", False) or getattr(sender, "is_self", False):
            return
        if is_allowed(sender.id):
            return
        if is_blocked(sender.id):
            await block_sender(sender)
            return

        limit = get_pm_max_warns(config.MAX_PM_WARN)
        warns = get_warns(sender.id) + 1
        set_warns(sender.id, warns)

        old_message = ACTIVE_WARN_MSG.pop(sender.id, None)
        if old_message:
            try:
                await old_message.delete()
            except RPCError:
                LOG.exception("Could not remove previous PM warning for %s.", sender.id)

        warning = config.PM_WARNING_TEXT.format(
            assistant=config.ASSISTANT_NAME,
            owner=config.OWNER_NAME,
            warn=warns,
            max=limit,
        )
        ACTIVE_WARN_MSG[sender.id] = await send_warning(sender.id, warning)

        try:
            await log_pm(sender, warns, limit)
        except RPCError:
            LOG.exception("Could not send PM permit alert for user %s.", sender.id)

        if warns >= limit:
            try:
                await client.send_message(
                    sender.id,
                    f"⛔ You reached the PM warning limit and were blocked by "
                    f"{config.ASSISTANT_NAME}. Contact the owner through another "
                    "channel if this was a mistake.",
                )
            except RPCError:
                LOG.exception("Could not notify blocked user %s.", sender.id)

            blocked = await block_sender(sender)
            ACTIVE_WARN_MSG.pop(sender.id, None)
            try:
                await bot.send_message(
                    config.LOG_GROUP_ID,
                    f"{'⛔' if blocked else '⚠️'} User `{sender.id}` reached "
                    f"`{limit}` PM warnings. "
                    f"{'Blocked on' if blocked else 'Denylisted; Telegram block failed on'} "
                    f"`{account_name}`.",
                )
            except RPCError:
                LOG.exception("Could not log PM block for user %s.", sender.id)

    @client.on(events.NewMessage(incoming=True))
    async def pm_permit_handler(event):
        await pm_handler(event)

    @bot.on(events.CallbackQuery(
        pattern=rb"^pm:(allow|block):([A-Za-z0-9_-]+):(\d+)$",
    ))
    async def pm_action_callback(event):
        await handle_pm_action(event)

    @client.on(events.NewMessage(
        outgoing=True,
        pattern=r"\.(a|allow)(?:\s+(.+))?$",
    ))
    async def allow_cmd(event):
        target = await resolve_target(event, event.pattern_match.group(2))
        if target is None or getattr(target, "bot", False):
            await event.edit("Reply to a user or use `.allow <user_id|username>`.")
            return

        allow_user(target.id)
        clear_warns(target.id)
        unblocked_accounts, failed_accounts = await unblock_from_all_accounts(
            target.id,
            preferred_name=account_name,
            preferred=target,
        )
        previous = ACTIVE_WARN_MSG.pop(target.id, None)
        if previous:
            try:
                await previous.delete()
            except RPCError:
                LOG.exception("Could not remove PM warning for %s.", target.id)
        await event.delete()
        try:
            await client.send_message(
                target.id,
                f"✅ PM access approved by {config.ASSISTANT_NAME}'s owner.",
            )
        except RPCError:
            LOG.exception("Could not notify approved user %s.", target.id)
        if event.chat_id != target.id:
            await client.send_message(
                event.chat_id,
                f"✅ PM access approved for `{target.id}`. "
                f"Unblocked on `{', '.join(unblocked_accounts) or 'none'}`."
                + (
                    f" Telegram unblock failed on `{', '.join(failed_accounts)}`."
                    if failed_accounts else ""
                ),
            )

    @client.on(events.NewMessage(
        outgoing=True,
        pattern=r"\.(da|disallow)(?:\s+(.+))?$",
    ))
    async def disallow_cmd(event):
        target = await resolve_target(event, event.pattern_match.group(2))
        if target is None or getattr(target, "bot", False):
            await event.edit("Reply to a user or use `.disallow <user_id|username>`.")
            return

        disallow_user(target.id)
        clear_warns(target.id)
        await event.delete()
        await client.send_message(
            event.chat_id,
            f"❌ PM access revoked for `{target.id}`. They will need approval again.",
        )

    @client.on(events.NewMessage(
        outgoing=True,
        pattern=r"\.pmblock(?:\s+(.+))?$",
    ))
    async def block_cmd(event):
        target = await resolve_target(event, event.pattern_match.group(1))
        if target is None or getattr(target, "bot", False):
            await event.edit("Reply to a user or use `.pmblock <user_id|username>`.")
            return

        await event.delete()
        blocked = await block_sender(target)
        await client.send_message(
            event.chat_id,
            f"{'⛔ Blocked' if blocked else '⚠️ Denylisted, Telegram block failed'} "
            f"`{target.id}`.",
        )

    @client.on(events.NewMessage(
        outgoing=True,
        pattern=r"\.pmunblock(?:\s+(.+))?$",
    ))
    async def unblock_cmd(event):
        target = await resolve_target(event, event.pattern_match.group(1))
        if target is None or getattr(target, "bot", False):
            await event.edit("Reply to a user or use `.pmunblock <user_id|username>`.")
            return

        await event.delete()
        unblocked_accounts, failed_accounts = await unblock_from_all_accounts(
            target.id,
            preferred_name=account_name,
            preferred=target,
        )

        if failed_accounts:
            await client.send_message(
                event.chat_id,
                f"⚠️ User `{target.id}` unblocked on "
                f"`{', '.join(unblocked_accounts) or 'none'}`; failed on "
                f"`{', '.join(failed_accounts)}`. User remains on the denylist.",
            )
            return

        unblock_user(target.id)
        clear_warns(target.id)
        await client.send_message(
            event.chat_id,
            f"✅ User `{target.id}` removed from the denylist and unblocked on "
            f"all active accounts.",
        )

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.pmstatus$"))
    async def pm_status(event):
        if not event.is_private:
            return await event.edit("Use `.pmstatus` in a private chat.")
        target = await event.get_chat()
        status = (
            "✅ Approved" if is_allowed(target.id)
            else "⛔ Blocked" if is_blocked(target.id)
            else "🕓 Pending approval"
        )
        warns = get_warns(target.id)
        limit = get_pm_max_warns(config.MAX_PM_WARN)
        await event.edit(
            f"🔐 **PM Permit Status**\n\n"
            f"User: `{target.id}`\n"
            f"Status: {status}\n"
            f"Warnings: `{warns}/{limit}`"
        )

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.pmusers$"))
    async def pm_users(event):
        approved = get_approved_users()
        blocked = get_blocked_users()
        text = (
            "🔐 **PM Permit Lists**\n\n"
            f"✅ Approved ({len(approved)}): "
            + (", ".join(f"`{user_id}`" for user_id in approved[:30]) or "None")
            + "\n"
            f"⛔ Blocked ({len(blocked)}): "
            + (", ".join(f"`{user_id}`" for user_id in blocked[:30]) or "None")
        )
        await event.edit(text)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.pmwarns$"))
    async def pm_warnings(event):
        warnings = sorted(get_all_warns().items(), key=lambda item: (-item[1], item[0]))
        if not warnings:
            return await event.edit("ℹ️ No pending PM warnings.")
        lines = [
            f"• `{user_id}` — {count} warning(s)"
            for user_id, count in warnings[:30]
        ]
        await event.edit("⚠️ **Pending PM Warnings**\n\n" + "\n".join(lines))

    @client.on(events.NewMessage(
        outgoing=True,
        pattern=r"\.pmsetwarns(?:\s+(\d+))?$",
    ))
    async def set_warning_limit(event):
        value = event.pattern_match.group(1)
        current = get_pm_max_warns(config.MAX_PM_WARN)
        if value is None:
            return await event.edit(
                f"Current PM auto-block limit: `{current}` warnings.\n"
                "Set it with `.pmsetwarns <1-20>`."
            )
        limit = int(value)
        if not 1 <= limit <= MAX_PM_WARN_LIMIT:
            return await event.edit("Warning limit must be between `1` and `20`.")
        set_pm_max_warns(limit)
        await event.edit(
            f"✅ PM auto-block limit set to `{limit}` warnings for all accounts."
        )

    @client.on(events.NewMessage(
        outgoing=True,
        pattern=r"\.pmresetwarns(?:\s+(.+))?$",
    ))
    async def reset_warnings(event):
        target = await resolve_target(event, event.pattern_match.group(1))
        if target is None:
            return await event.edit(
                "Reply to a user or use `.pmresetwarns <user_id|username>`."
            )
        clear_warns(target.id)
        await event.edit(f"✅ PM warnings reset for `{target.id}`.")
