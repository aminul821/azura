import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import main


class FakeBot:
    def __init__(self):
        self.send_message = AsyncMock()
        self.run_until_disconnected = AsyncMock()
        self.disconnect = AsyncMock()
        self.handlers = []

    def on(self, builder):
        def register(handler):
            self.handlers.append((builder, handler))
            return handler

        return register


class MainLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_pending_user_sessions_do_not_stop_helper_bot(self):
        user = SimpleNamespace(
            is_user_authorized=AsyncMock(return_value=False),
            disconnect=AsyncMock(),
            run_until_disconnected=AsyncMock(),
        )
        helper_bot = FakeBot()
        helper_module = SimpleNamespace(
            bot=helper_bot,
            start_bot=AsyncMock(),
        )
        account = {"name": "main"}

        main.clients.clear()
        main.clients_by_name.clear()
        with (
            patch.dict("sys.modules", {"bot": helper_module}),
            patch.object(main.config, "validate_configuration"),
            patch.object(main, "ACCOUNTS", [account]),
            patch.object(main, "start_user", new=AsyncMock(return_value=user)),
        ):
            await main.main()

        helper_bot.run_until_disconnected.assert_awaited_once()
        user.run_until_disconnected.assert_not_awaited()
        user.disconnect.assert_awaited_once()
        helper_bot.disconnect.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
