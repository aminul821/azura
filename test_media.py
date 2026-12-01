import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telethon import events

import config
from plugins import logger, telegraph
from plugins.media_utils import resolve_saved_media


class FakeClient:
    def __init__(self):
        self.handlers = []
        self.name = "test-account"
        self.download_media = AsyncMock()

    def on(self, builder):
        def register(handler):
            self.handlers.append((handler, builder))
            return handler

        return register


class MediaPluginTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_telegram_post_link_resolves_to_media(self):
        stored_media = object()
        client = SimpleNamespace(
            get_entity=AsyncMock(return_value="channel-entity"),
            get_messages=AsyncMock(
                return_value=SimpleNamespace(media=stored_media),
            ),
        )

        with patch(
            "plugins.media_utils.get_gif",
            return_value="https://t.me/azuramedia/321",
        ):
            media = await resolve_saved_media(client, "ping")

        self.assertIs(media, stored_media)
        client.get_entity.assert_awaited_once_with("azuramedia")
        client.get_messages.assert_awaited_once_with("channel-entity", ids=321)

    async def test_saved_direct_media_url_is_returned_unchanged(self):
        client = SimpleNamespace()
        source = "https://telegra.ph/file/example.gif"

        with patch("plugins.media_utils.get_gif", return_value=source):
            media = await resolve_saved_media(client, "pm")

        self.assertEqual(media, source)

    async def test_dm_media_is_downloaded_before_helper_bot_upload(self):
        client = FakeClient()
        bot = SimpleNamespace(
            send_file=AsyncMock(),
            send_message=AsyncMock(),
        )
        async def download_media(_message, file):
            with open(file, "wb") as downloaded:
                downloaded.write(b"photo bytes")
            return file

        client.download_media.side_effect = download_media

        logger.setup(client, bot=bot)
        handler = next(
            handler
            for handler, builder in client.handlers
            if isinstance(builder, events.NewMessage)
            and builder.incoming
            and builder.pattern is None
        )
        sender = SimpleNamespace(
            id=42,
            first_name="Sender",
            username="sender",
            bot=False,
            is_self=False,
        )
        event = SimpleNamespace(
            is_private=True,
            chat_id=42,
            id=7,
            media=object(),
            file=SimpleNamespace(ext=".jpg"),
            message=object(),
            raw_text="photo",
            get_sender=AsyncMock(return_value=sender),
        )

        try:
            await handler(event)

            client.download_media.assert_awaited_once()
            self.assertEqual(
                client.download_media.await_args.args[0],
                event.message,
            )
            uploaded_path = client.download_media.await_args.kwargs["file"]
            self.assertTrue(uploaded_path.startswith("/tmp/azura-dm-"))
            bot.send_file.assert_awaited_once()
            self.assertEqual(bot.send_file.await_args.args[1], uploaded_path)
            profile_button = bot.send_file.await_args.kwargs["buttons"][0][0]
            self.assertEqual(profile_button.type.url, "https://t.me/sender")
            self.assertFalse(os.path.exists(uploaded_path))
        finally:
            path = client.download_media.await_args.kwargs.get("file")
            if path and os.path.exists(path):
                os.remove(path)

    async def test_dm_profile_button_uses_id_link_without_username(self):
        client = FakeClient()
        bot = SimpleNamespace(
            send_file=AsyncMock(),
            send_message=AsyncMock(),
        )
        logger.setup(client, bot=bot)
        handler = next(
            handler
            for handler, builder in client.handlers
            if isinstance(builder, events.NewMessage)
            and builder.incoming
            and builder.pattern is None
        )
        sender = SimpleNamespace(
            id=42,
            first_name="Sender",
            username=None,
            bot=False,
            is_self=False,
        )
        event = SimpleNamespace(
            is_private=True,
            chat_id=42,
            id=8,
            media=None,
            raw_text="hello",
            get_sender=AsyncMock(return_value=sender),
        )

        await handler(event)

        profile_button = bot.send_message.await_args.kwargs["buttons"][0][0]
        self.assertEqual(profile_button.type.url, "tg://user?id=42")

    async def test_tg_uploads_to_configured_public_telegram_channel(self):
        client = FakeClient()
        bot = SimpleNamespace(
            send_file=AsyncMock(return_value=SimpleNamespace(id=321)),
        )
        telegraph.setup(client, bot=bot)
        handler = next(
            handler
            for handler, builder in client.handlers
            if isinstance(builder, events.NewMessage)
            and builder.outgoing
            and builder.pattern is not None
        )
        reply = SimpleNamespace(
            media=object(),
        )
        async def download_media(path):
            with open(path, "wb") as downloaded:
                downloaded.write(b"gif bytes")
            return path

        reply.download_media = AsyncMock(side_effect=download_media)
        event = SimpleNamespace(
            reply_to_msg_id=1,
            get_reply_message=AsyncMock(return_value=reply),
            edit=AsyncMock(),
        )

        with patch.object(config, "TG_STORAGE_CHANNEL", "azuramedia"):
            await handler(event)

        bot.send_file.assert_awaited_once()
        self.assertEqual(bot.send_file.await_args.args[0], "@azuramedia")
        self.assertEqual(
            bot.send_file.await_args.args[1],
            reply.download_media.await_args.args[0],
        )
        self.assertIn("https://t.me/azuramedia/321", event.edit.await_args.args[0])
        temp_path = reply.download_media.await_args.args[0]
        self.assertFalse(os.path.exists(temp_path))

    async def test_tg_reports_channel_upload_failure(self):
        client = FakeClient()
        bot = SimpleNamespace(
            send_file=AsyncMock(side_effect=RuntimeError("channel permission denied")),
        )
        telegraph.setup(client, bot=bot)
        handler = next(
            handler
            for handler, builder in client.handlers
            if isinstance(builder, events.NewMessage)
            and builder.outgoing
            and builder.pattern is not None
        )
        reply = SimpleNamespace(
            media=object(),
            download_media=AsyncMock(side_effect=lambda path: path),
        )
        event = SimpleNamespace(
            reply_to_msg_id=1,
            get_reply_message=AsyncMock(return_value=reply),
            edit=AsyncMock(),
        )

        with patch.object(config, "TG_STORAGE_CHANNEL", "azuramedia"):
            await handler(event)

        self.assertIn("helper bot is an admin", event.edit.await_args.args[0])


if __name__ == "__main__":
    unittest.main()
