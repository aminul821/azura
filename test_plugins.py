import asyncio
import json
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import config
from plugins import afk, azura
from session_login import is_owner_message, register_session_commands


class FakeClient:
    def __init__(self):
        self.handlers = []
        self.loop = asyncio.get_running_loop()

    def on(self, builder):
        def register(handler):
            self.handlers.append((builder, handler))
            return handler

        return register


class FakeBot(FakeClient):
    def __init__(self):
        super().__init__()
        self.send_message = AsyncMock()
        self.send_file = AsyncMock(
            return_value=SimpleNamespace(delete=AsyncMock())
        )


class PluginTests(unittest.IsolatedAsyncioTestCase):
    def test_session_controls_are_private_and_owner_only(self):
        with patch.object(config, "OWNER_ID", 123):
            self.assertTrue(
                is_owner_message(SimpleNamespace(is_private=True, sender_id=123))
            )
            self.assertFalse(
                is_owner_message(SimpleNamespace(is_private=False, sender_id=123))
            )
            self.assertFalse(
                is_owner_message(SimpleNamespace(is_private=True, sender_id=456))
            )

    async def test_owner_can_authorize_a_session_with_a_qr_code(self):
        bot = FakeBot()

        async def wait_for_qr(timeout):
            qr.wait_started = True

        qr = SimpleNamespace(
            url="tg://login?token=one-time",
            wait_started=False,
            wait=AsyncMock(side_effect=wait_for_qr),
        )

        async def send_qr(*_args, **_kwargs):
            self.assertTrue(qr.wait_started)
            return SimpleNamespace(delete=AsyncMock())

        bot.send_file.side_effect = send_qr
        user = SimpleNamespace(
            is_user_authorized=AsyncMock(return_value=False),
            qr_login=AsyncMock(return_value=qr),
        )
        activate = AsyncMock()
        accounts = [{"name": "main"}]

        with patch.object(config, "OWNER_ID", 123), patch.object(
            config, "LOG_GROUP_ID", -100123
        ):
            login_tasks = register_session_commands(
                bot,
                accounts,
                {"main": user},
                activate,
            )
            handler = next(
                handler
                for builder, handler in bot.handlers
                if getattr(
                    getattr(builder.pattern, "__self__", None),
                    "pattern",
                    "",
                ).startswith("^/login")
            )
            event = SimpleNamespace(
                is_private=True,
                sender_id=123,
                chat_id=123,
                pattern_match=SimpleNamespace(group=lambda _: "main"),
                reply=AsyncMock(),
            )
            await handler(event)
            task = login_tasks["main"]
            await task

        bot.send_file.assert_awaited_once()
        qr.wait.assert_awaited_once_with(timeout=50)
        activate.assert_awaited_once_with(accounts[0], user)
        bot.send_message.assert_any_await(123, "Session `main` authorized and started.")

    async def test_afk_activation_reply_does_not_disable_afk(self):
        afk.AFK_ACTIVE = False
        afk.INTERNAL_SEND = False
        afk.LAST_ACTIVE = time.time()
        client = FakeClient()
        afk.setup(client)
        task = next(
            task for task in asyncio.all_tasks()
            if task is not asyncio.current_task()
            and task.get_coro().__name__ == "auto_afk"
        )

        try:
            activate = next(
                handler
                for builder, handler in client.handlers
                if builder.outgoing and builder.pattern is not None
            )
            deactivate = next(
                handler
                for builder, handler in client.handlers
                if builder.outgoing and builder.pattern is None
            )

            async def reply(text):
                outgoing_event = SimpleNamespace(raw_text=text, reply=reply)
                await deactivate(outgoing_event)
                return SimpleNamespace(id=1)

            event = SimpleNamespace(
                raw_text=".afk meeting",
                pattern_match=SimpleNamespace(group=lambda _: "meeting"),
                reply=reply,
            )
            await activate(event)

            self.assertTrue(afk.AFK_ACTIVE)
            self.assertFalse(afk.INTERNAL_SEND)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            afk.AFK_ACTIVE = False

    async def test_special_user_changes_apply_without_restart(self):
        client = FakeClient()
        with tempfile.TemporaryDirectory() as temp_dir:
            special_file = f"{temp_dir}/special_users.json"
            with patch.object(azura, "SPECIAL_FILE", special_file):
                with open(special_file, "w", encoding="utf-8") as file:
                    json.dump([], file)
                azura.setup(client)
                handler = client.handlers[0][1]
                with open(special_file, "w", encoding="utf-8") as file:
                    json.dump([42], file)

                message = SimpleNamespace(delete=AsyncMock())
                event = SimpleNamespace(
                    is_private=True,
                    sender_id=42,
                    raw_text="azura",
                    reply=AsyncMock(return_value=message),
                )
                with patch("plugins.azura.asyncio.sleep", new_callable=AsyncMock):
                    await handler(event)

                event.reply.assert_awaited_once()
                message.delete.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
