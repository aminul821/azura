import asyncio
import logging

from telethon import TelegramClient

import config
from accounts import ACCOUNTS
from loader import load_plugins

logging.basicConfig(
    level=logging.INFO,
    format="Azura | %(levelname)s | %(message)s",
)
LOG = logging.getLogger("Azura")

clients = []


async def start_user(account, helper_bot):
    user = TelegramClient(
        account["session"],
        account["api_id"],
        account["api_hash"],
    )
    try:
        await user.start()
        me = await user.get_me()

        if config.OWNER_ID is None:
            config.OWNER_ID = me.id

        user.name = account["name"]
        user.me = me
        user.log_group = config.LOG_GROUP_ID
        LOG.info("%s logged in as %s", user.name, me.first_name)

        load_plugins(user, helper_bot=helper_bot)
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
            clients.append(await start_user(account, helper_bot=bot))

        await bot.send_message(
            config.LOG_GROUP_ID,
            "Azura started.\n"
            f"Accounts online: {len(clients)}\n"
            "Helper bot online.",
        )
        LOG.info("All accounts and plugins are running")

        await asyncio.gather(
            bot.run_until_disconnected(),
            *(client.run_until_disconnected() for client in clients),
        )
    finally:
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
