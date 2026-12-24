import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import settings  # noqa: E402


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = os.path.join(self.dir, "sub", "settings.json")
        patcher = mock.patch.object(settings, "settings_path", return_value=self.path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_raw(self, text):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_defaults_when_missing(self):
        self.assertEqual(settings.load(), settings.DEFAULTS)

    def test_roundtrip(self):
        values = {"format": "mp4", "quality_mp3": "320", "quality_mp4": "720",
                  "output_dir": self.dir, "language": "pl"}
        settings.save(values)
        self.assertEqual(settings.load(), values)

    def test_file_from_before_the_language_choice_loads_the_same(self):
        old = {"format": "mp4", "quality_mp3": "320", "quality_mp4": "720",
               "output_dir": self.dir}
        self.write_raw(json.dumps(old))
        self.assertEqual(settings.load(), {**old, "language": "auto"})

    def test_corrupt_file_falls_back_to_defaults(self):
        self.write_raw("{not json")
        self.assertEqual(settings.load(), settings.DEFAULTS)

    def test_invalid_values_are_ignored_individually(self):
        self.write_raw(json.dumps({"format": "avi", "quality_mp3": "320",
                                   "quality_mp4": 5, "output_dir": "/does/not/exist",
                                   "language": "de"}))
        loaded = settings.load()
        self.assertEqual(loaded["format"], settings.DEFAULTS["format"])
        self.assertEqual(loaded["quality_mp3"], "320")
        self.assertEqual(loaded["quality_mp4"], settings.DEFAULTS["quality_mp4"])
        self.assertEqual(loaded["output_dir"], "")
        self.assertEqual(loaded["language"], "auto")

    def test_save_failure_is_silent(self):
        with mock.patch.object(settings.os, "makedirs", side_effect=OSError):
            settings.save(settings.DEFAULTS)  # must not raise


if __name__ == "__main__":
    unittest.main()
