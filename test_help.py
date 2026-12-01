import types
import unittest

from telethon import events

from plugins.help import COMMAND_DESCRIPTIONS, PLUGIN_DESCRIPTIONS, extract_commands


class HelpCommandTests(unittest.TestCase):
    def test_extracts_commands_from_telethon_registered_handlers(self):
        module = types.ModuleType("plugins.example")

        def make_handler(name):
            def handler(_event):
                pass

            handler.__module__ = name
            return handler

        handlers = [
            (
                make_handler(module.__name__),
                events.NewMessage(outgoing=True, pattern=r"\.(health|uptime)$"),
            ),
            (
                make_handler(module.__name__),
                events.NewMessage(outgoing=True, pattern=r"\.update$"),
            ),
            (
                make_handler(module.__name__),
                events.NewMessage(outgoing=True, pattern=r"\.restart$"),
            ),
            (
                make_handler(module.__name__),
                events.NewMessage(incoming=True, pattern=r"\.internal$"),
            ),
            (
                make_handler("plugins.other"),
                events.NewMessage(outgoing=True, pattern=r"\.other$"),
            ),
        ]

        class FakeClient:
            def list_event_handlers(self):
                return handlers

        self.assertEqual(
            extract_commands(FakeClient(), module),
            [".health", ".restart", ".update", ".uptime"],
        )
        self.assertIn(".restart", COMMAND_DESCRIPTIONS)
        self.assertIn(".update", COMMAND_DESCRIPTIONS)
        self.assertIn("Approve", PLUGIN_DESCRIPTIONS["pm_permit"])


if __name__ == "__main__":
    unittest.main()
