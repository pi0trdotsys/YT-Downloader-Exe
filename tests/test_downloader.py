import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import downloader  # noqa: E402


class BuildOptionsTests(unittest.TestCase):
    def test_mp3_uses_ffmpeg_extract_audio(self):
        opts = downloader.build_options("mp3", "out")
        self.assertEqual(opts["format"], "bestaudio/best")
        self.assertEqual(opts["postprocessors"][0]["preferredcodec"], "mp3")

    def test_mp4_has_no_postprocessors(self):
        opts = downloader.build_options("mp4", "out")
        self.assertNotIn("postprocessors", opts)

    def test_output_dir_and_cookies(self):
        opts = downloader.build_options("mp4", "out", cookies="c.txt")
        self.assertTrue(opts["outtmpl"].startswith("out"))
        self.assertEqual(opts["cookiefile"], "c.txt")

    def test_invalid_format(self):
        with self.assertRaises(ValueError):
            downloader.build_options("avi", "out")


class HookOptionsTests(unittest.TestCase):
    def test_postprocessor_hook_is_registered(self):
        hook = object()
        opts = downloader.build_options("mp3", "out", postprocessor_hook=hook)
        self.assertEqual(opts["postprocessor_hooks"], [hook])


class CancelTests(unittest.TestCase):
    def test_cancelled_before_any_progress_raises(self):
        import threading
        from unittest import mock

        event = threading.Event()
        event.set()

        class FakeYDL:
            def __init__(self, opts):
                self.opts = opts

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def extract_info(self, url, download):
                self.opts["progress_hooks"][0]({"status": "downloading"})
                return {"title": "x"}

        with mock.patch.object(downloader.yt_dlp, "YoutubeDL", FakeYDL):
            with self.assertRaises(downloader.Cancelled):
                downloader.download("u", "mp4", "out", cancel_event=event)

    def test_returns_title_when_not_cancelled(self):
        from unittest import mock

        class FakeYDL:
            def __init__(self, opts):
                self.opts = opts

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def extract_info(self, url, download):
                return {"title": "My video"}

        with mock.patch.object(downloader.yt_dlp, "YoutubeDL", FakeYDL):
            self.assertEqual(downloader.download("u", "mp4", "out"), "My video")


class ProgressTests(unittest.TestCase):
    def test_percent(self):
        d = {"downloaded_bytes": 50, "total_bytes": 200, "speed": 10, "eta": 15}
        self.assertEqual(downloader.progress_from_hook(d), (25.0, 10, 15))

    def test_unknown_total(self):
        self.assertEqual(downloader.progress_from_hook({})[0], 0.0)

    def test_format_speed(self):
        self.assertEqual(downloader.format_speed(None), "N/A")
        self.assertEqual(downloader.format_speed(1024 * 1024), "1.00 MiB/s")


if __name__ == "__main__":
    unittest.main()
