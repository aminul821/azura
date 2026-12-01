import argparse
import asyncio
from pathlib import Path

from telethon import TelegramClient

from accounts import ACCOUNTS


async def login(account):
    Path(account["session"]).parent.mkdir(parents=True, exist_ok=True)
    client = TelegramClient(
        account["session"],
        account["api_id"],
        account["api_hash"],
    )
    try:
        await client.start()
        me = await client.get_me()
        print(f"Session {account['name']} authorized as {me.first_name}.")
    finally:
        await client.disconnect()


def main():
    parser = argparse.ArgumentParser(
        description="Authorize an Azura session interactively from a trusted terminal."
    )
    parser.add_argument(
        "session",
        choices=[account["name"] for account in ACCOUNTS],
        help="Configured session slot to authorize",
    )
    args = parser.parse_args()
    account = next(item for item in ACCOUNTS if item["name"] == args.session)
    asyncio.run(login(account))


if __name__ == "__main__":
    main()
