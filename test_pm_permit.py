import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telethon import events

import config
import storage
from plugins.pm_permit import setup


class FakeClient:
    def __init__(self, name="main"):
        self.handlers = []
        self.name = name
        self.send_message = AsyncMock()
        self.send_file = AsyncMock()
        self.request = AsyncMock()
        self.get_entity = AsyncMock()

    def on(self, builder):
        def register(handler):
            self.handlers.append((handler, builder))
            return handler

        return register

    async def __call__(self, request):
        return await self.request(request)


class PermitBot(FakeClient):
    pass


class PMPermitTests(unittest.IsolatedAsyncioTestCase):
    async def test_unapproved_user_is_warned_logged_and_blocked_at_limit(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.object(
            storage,
            "DATA_FILE",
            f"{temp_dir}/data.json",
        ), patch.object(config, "MAX_PM_WARN", 1), patch.object(
            config,
            "OWNER_ID",
            123,
        ), patch.object(config, "LOG_GROUP_ID", -100123):
            client = FakeClient()
            bot = PermitBot()
            setup(client, bot=bot)
            handler = next(
                handler
                for handler, builder in client.handlers
                if isinstance(builder, events.NewMessage)
                and builder.incoming
                and builder.pattern is None
            )
            sender = SimpleNamespace(
                id=456,
                first_name="New user",
                bot=False,
                is_self=False,
            )
            event = SimpleNamespace(
                is_private=True,
                get_sender=AsyncMock(return_value=sender),
            )

            await handler(event)

            self.assertTrue(storage.is_blocked(sender.id))
            self.assertFalse(storage.is_allowed(sender.id))
            self.assertEqual(storage.get_warns(sender.id), 0)
            client.request.assert_awaited_once()
            bot.send_message.assert_awaited()
            self.assertTrue(
                any(
                    "PM Permit Request" in str(call.args[1])
                    for call in bot.send_message.await_args_list
                    if len(call.args) > 1
                )
            )

    async def test_log_button_actions_are_owner_only_and_decode_callback_data(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.object(
            storage,
            "DATA_FILE",
            f"{temp_dir}/data.json",
        ), patch.object(config, "OWNER_ID", 123):
            client = FakeClient()
            bot = PermitBot()
            setup(client, bot=bot)
            callback = next(
                handler
                for handler, builder in bot.handlers
                if isinstance(builder, events.CallbackQuery)
            )
            event = SimpleNamespace(
                sender_id=123,
                pattern_match=SimpleNamespace(
                    groups=lambda: (b"allow", b"main", b"456")
                ),
                answer=AsyncMock(),
                edit=AsyncMock(),
            )

            await callback(event)

            self.assertTrue(storage.is_allowed(456))
            event.edit.assert_awaited_once()

            denied = SimpleNamespace(
                sender_id=999,
                pattern_match=SimpleNamespace(
                    groups=lambda: (b"block", b"main", b"789")
                ),
                answer=AsyncMock(),
            )
            await callback(denied)
            self.assertFalse(storage.is_blocked(789))
            denied.answer.assert_awaited_once()

            target = SimpleNamespace(id=789)
            client.get_entity.return_value = target
            owner_block = SimpleNamespace(
                sender_id=123,
                pattern_match=SimpleNamespace(
                    groups=lambda: (b"block", b"main", b"789")
                ),
                answer=AsyncMock(),
                edit=AsyncMock(),
            )
            await callback(owner_block)
            self.assertTrue(storage.is_blocked(789))
            self.assertEqual(client.request.await_count, 2)


if __name__ == "__main__":
    unittest.main()
