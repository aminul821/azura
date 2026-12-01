import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from storage import (
    allow_user,
    block_user,
    clear_warns,
    get_all_warns,
    get_approved_users,
    get_blocked_users,
    get_pm_max_warns,
    get_warns,
    is_allowed,
    is_blocked,
    set_pm_max_warns,
    set_warns,
    unblock_user,
)


class PermitStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_path = str(Path(self.temp_dir.name) / "data.json")
        self.patch_data_file = patch("storage.DATA_FILE", self.data_path)
        self.patch_data_file.start()
        self.addCleanup(self.patch_data_file.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def test_allow_and_block_are_mutually_exclusive(self):
        block_user(42)
        self.assertTrue(is_blocked(42))
        allow_user(42)
        self.assertTrue(is_allowed(42))
        self.assertFalse(is_blocked(42))
        block_user(42)
        self.assertFalse(is_allowed(42))
        self.assertTrue(is_blocked(42))
        unblock_user(42)
        self.assertFalse(is_blocked(42))

    def test_warning_limit_and_counts_persist(self):
        self.assertEqual(get_pm_max_warns(3), 3)
        set_pm_max_warns(7)
        set_warns(42, 2)
        self.assertEqual(get_pm_max_warns(3), 7)
        self.assertEqual(get_warns(42), 2)
        self.assertEqual(get_all_warns(), {42: 2})
        clear_warns(42)
        self.assertEqual(get_all_warns(), {})

    def test_warning_limit_is_bounded(self):
        for invalid in (0, 21):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    set_pm_max_warns(invalid)

    def test_existing_data_is_migrated_without_losing_approvals(self):
        with open(self.data_path, "w", encoding="utf-8") as file:
            json.dump({"approved_users": [42], "pm_warns": {}, "gifs": {}}, file)
        self.assertTrue(is_allowed(42))
        self.assertEqual(get_blocked_users(), [])
        self.assertEqual(get_approved_users(), [42])


if __name__ == "__main__":
    unittest.main()
