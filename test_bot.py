import unittest
from unittest.mock import patch

import config
from accounts import build_accounts
from plugins.auto_downloafer import is_video_link


class ConfigurationTests(unittest.TestCase):
    def test_validation_reports_missing_required_values(self):
        with patch.multiple(
            config,
            API_ID=0,
            API_HASH="",
            BOT_TOKEN="",
            LOG_GROUP_ID=None,
            OWNER_ID=None,
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "API_ID.*API_HASH.*BOT_TOKEN.*LOG_GROUP_ID.*OWNER_ID",
            ):
                config.validate_configuration()

    def test_account_sessions_are_built_from_names(self):
        accounts = build_accounts("main, alt")

        self.assertEqual([account["name"] for account in accounts], ["main", "alt"])
        self.assertEqual(
            [account["session"] for account in accounts],
            ["sessions/main", "sessions/alt"],
        )

    def test_account_names_cannot_escape_session_directory(self):
        with self.assertRaisesRegex(ValueError, "Session names"):
            build_accounts("../outside")

    def test_account_names_must_be_unique(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            build_accounts("main,main")

    def test_account_slots_are_limited_to_two(self):
        with self.assertRaisesRegex(ValueError, "up to two"):
            build_accounts("main,alt,third")

    def test_downloader_only_accepts_supported_video_hosts(self):
        self.assertTrue(is_video_link("https://youtu.be/example"))
        self.assertTrue(is_video_link("https://www.instagram.com/reel/example"))
        self.assertFalse(is_video_link("https://youtube.com.example.org/video"))
        self.assertFalse(is_video_link("https://youtube.com@127.0.0.1/video"))
        self.assertFalse(is_video_link("ftp://youtube.com/video"))


if __name__ == "__main__":
    unittest.main()
