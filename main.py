import asyncio
import logging
from pathlib import Path

from telethon import TelegramClient

import config
from accounts import ACCOUNTS
from loader import load_plugins
from azura_core.ai_router import ai_router
from session_login import register_session_commands

logging.basicConfig(
    level=logging.INFO,
    format="Azura | %(levelname)s | %(message)s",
)
LOG = logging.getLogger("Azura")

clients = []
clients_by_name = {}


async def activate_user(account, user, helper_bot):
    me = await user.get_me()
    user.name = account["name"]
    user.me = me
    user.log_group = config.LOG_GROUP_ID
    LOG.info("%s logged in as %s", user.name, me.first_name)
    load_plugins(user, helper_bot=helper_bot)


async def start_user(account, helper_bot):
    Path(account["session"]).parent.mkdir(parents=True, exist_ok=True)
    user = TelegramClient(
        account["session"],
        account["api_id"],
        account["api_hash"],
    )
    try:
        await user.connect()
        if await user.is_user_authorized():
            await activate_user(account, user, helper_bot)
        else:
            LOG.info(
                "Session %s needs QR authorization. Use /login %s with the helper bot.",
                account["name"],
                account["name"],
            )
        return user
    except BaseException:
        await user.disconnect()
        raise


async def main():
    config.validate_configuration()
    LOG.info("Starting Azura userbot")

    from bot import bot, start_bot

    try:
        await start_bot()
        for account in ACCOUNTS:
            user = await start_user(account, helper_bot=bot)
            clients.append(user)
            clients_by_name[account["name"]] = user

        register_session_commands(
            bot,
            ACCOUNTS,
            clients_by_name,
            lambda account, user: activate_user(account, user, bot),
        )

        authorized_count = sum(
            [await client.is_user_authorized() for client in clients]
        )

        await bot.send_message(
            config.LOG_GROUP_ID,
            "Azura started.\n"
            f"User accounts authorized: {authorized_count}/{len(clients)}\n"
            "Use /start with the helper bot, then /login <slot> for pending sessions.\n"
            "Helper bot online.",
        )
        LOG.info("Helper bot and %s authorized user account(s) are running", authorized_count)

        # Telethon starts update loops in connect(). Pending QR sessions must
        # stay connected for QRLogin.wait(), but run_until_disconnected() sends
        # GetStateRequest and fails for their not-yet-authorized auth keys.
        await bot.run_until_disconnected()
    finally:
        await ai_router.close()
        active_clients = [bot, *clients]
        await asyncio.gather(
            *(client.disconnect() for client in active_clients),
            return_exceptions=True,
        )


if __name__ == "__main__":
    try:
        config.validate_configuration()
    except RuntimeError as exc:
        LOG.error("%s", exc)
        raise SystemExit(2) from None

    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        LOG.info("Azura stopped")
