import asyncio
import json
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from plugins import afk, azura


class FakeClient:
    def __init__(self):
        self.handlers = []
        self.loop = asyncio.get_running_loop()

    def on(self, builder):
        def register(handler):
            self.handlers.append((builder, handler))
            return handler

        return register


class PluginTests(unittest.IsolatedAsyncioTestCase):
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
