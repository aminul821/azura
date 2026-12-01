import asyncio
import io
import logging

import qrcode
from telethon import events
from telethon.errors import SessionPasswordNeededError

import config

LOG = logging.getLogger("Azura")


def is_owner_message(event):
    return event.is_private and event.sender_id == config.OWNER_ID


def register_session_commands(bot, accounts, clients, activate_user):
    accounts_by_name = {account["name"]: account for account in accounts}
    login_tasks = {}

    async def authorize_session(name, chat_id):
        client = clients[name]
        qr_message = None
        try:
            if await client.is_user_authorized():
                await bot.send_message(chat_id, f"`{name}` is already authorized.")
                return

            active_ids = []
            for other_name, other_client in clients.items():
                if other_name != name and await other_client.is_user_authorized():
                    active_ids.append((await other_client.get_me()).id)

            qr = await client.qr_login(ignored_ids=active_ids)
            for _ in range(10):
                image = qrcode.make(qr.url)
                image_file = io.BytesIO()
                image.save(image_file, format="PNG")
                image_file.name = f"azura-{name}-login.png"
                image_file.seek(0)
                wait_task = asyncio.create_task(qr.wait(timeout=50))
                await asyncio.sleep(0)
                try:
                    qr_message = await bot.send_file(
                        chat_id,
                        image_file,
                        caption=(
                            f"Scan this QR with the Telegram account for `{name}` "
                            "using Settings > Devices > Link Desktop Device. "
                            "Never forward this QR."
                        ),
                    )

                    try:
                        await wait_task
                    except asyncio.TimeoutError:
                        await qr_message.delete()
                        qr_message = None
                        await qr.recreate()
                        continue
                finally:
                    if not wait_task.done():
                        wait_task.cancel()
                    await asyncio.gather(wait_task, return_exceptions=True)

                await activate_user(accounts_by_name[name], client)
                await bot.send_message(
                    chat_id,
                    f"Session `{name}` authorized and started.",
                )
                try:
                    await bot.send_message(
                        config.LOG_GROUP_ID,
                        f"Azura user session `{name}` authorized and started.",
                    )
                except Exception:
                    LOG.exception("Failed to log successful session authorization.")
                return

            await bot.send_message(
                chat_id,
                f"QR login for `{name}` expired. Run `/login {name}` to try again.",
            )
        except SessionPasswordNeededError:
            await bot.send_message(
                chat_id,
                "This account requires a 2FA password. For safety, Azura will not "
                "collect passwords in bot chat. Use the local terminal login "
                f"instructions for `{name}` in the README.",
            )
        except asyncio.CancelledError:
            await bot.send_message(chat_id, f"QR login for `{name}` cancelled.")
            raise
        except Exception:
            LOG.exception("QR login failed for session slot %s.", name)
            await bot.send_message(
                chat_id,
                f"Could not authorize `{name}`. Check the service logs and try again.",
            )
        finally:
            if qr_message is not None:
                try:
                    await qr_message.delete()
                except Exception:
                    LOG.warning("Could not remove expired QR message for %s.", name)
            if login_tasks.get(name) is asyncio.current_task():
                login_tasks.pop(name, None)

    @bot.on(events.NewMessage(
        incoming=True,
        pattern=r"^/start(?:@\w+)?$",
    ))
    async def start_command(event):
        if not is_owner_message(event):
            return
        await event.reply(
            "Azura session manager\n\n"
            "Use `/sessions` to see configured slots, `/login <slot>` to "
            "authorize one with a QR code, and `/cancel_login <slot>` to cancel."
        )

    @bot.on(events.NewMessage(
        incoming=True,
        pattern=r"^/sessions(?:@\w+)?$",
    ))
    async def sessions_command(event):
        if not is_owner_message(event):
            return

        lines = ["Configured user sessions:"]
        for name, client in clients.items():
            if await client.is_user_authorized():
                user = await client.get_me()
                lines.append(f"• `{name}` — authorized as {user.first_name}")
            elif name in login_tasks and not login_tasks[name].done():
                lines.append(f"• `{name}` — QR login in progress")
            else:
                lines.append(f"• `{name}` — needs login")
        await event.reply("\n".join(lines))

    @bot.on(events.NewMessage(
        incoming=True,
        pattern=r"^/login(?:@\w+)?(?:\s+([A-Za-z0-9_-]+))?$",
    ))
    async def login_command(event):
        if not is_owner_message(event):
            return

        name = event.pattern_match.group(1)
        if not name or name not in accounts_by_name:
            slots = ", ".join(f"`{slot}`" for slot in accounts_by_name)
            await event.reply(f"Usage: `/login <slot>`\nConfigured slots: {slots}")
            return
        if name in login_tasks and not login_tasks[name].done():
            await event.reply(f"QR login for `{name}` is already in progress.")
            return
        await event.reply(f"Starting QR login for `{name}`.")
        login_tasks[name] = asyncio.create_task(
            authorize_session(name, event.chat_id),
            name=f"azura-login-{name}",
        )

    @bot.on(events.NewMessage(
        incoming=True,
        pattern=r"^/cancel_login(?:@\w+)?(?:\s+([A-Za-z0-9_-]+))?$",
    ))
    async def cancel_login_command(event):
        if not is_owner_message(event):
            return

        name = event.pattern_match.group(1)
        if not name or name not in accounts_by_name:
            await event.reply("Usage: `/cancel_login <slot>`")
            return
        task = login_tasks.get(name)
        if task is None or task.done():
            await event.reply(f"No QR login is running for `{name}`.")
            return
        task.cancel()
        await event.reply(f"Cancelled QR login for `{name}`.")

    return login_tasks
