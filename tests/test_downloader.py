import hashlib
import http.server
import io
import os
import shutil
import sys
import tempfile
import threading
import unittest
import zipfile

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


def make_zip(tools=("ffmpeg.exe", "ffprobe.exe")):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for tool in tools:
            zf.writestr(f"ffmpeg-x/bin/{tool}", b"binary:" + tool.encode())
        zf.writestr("ffmpeg-x/../evil.txt", b"never extracted")
    return buf.getvalue()


class FfmpegInstallTests(unittest.TestCase):
    NAME = "test-build.zip"

    def serve(self, files):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                data = files.get(self.path.lstrip("/"))
                if data is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_address[1]}/"

    def install(self, archive, checksum=None, **kwargs):
        digest = checksum or hashlib.sha256(archive).hexdigest()
        url = self.serve({self.NAME: archive,
                          "checksums.sha256": f"{digest}  {self.NAME}\n".encode()})
        target = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, target, True)
        return target, lambda: downloader.install_ffmpeg(
            base_url=url, target_dir=target, archive_name=self.NAME, **kwargs
        )

    def test_installs_only_the_two_tools(self):
        calls = []
        _, run = self.install(make_zip(), on_progress=lambda *a: calls.append(a))
        result = run()
        self.assertEqual(sorted(os.listdir(result)), ["ffmpeg.exe", "ffprobe.exe"])
        self.assertTrue(calls and calls[-1][0] == 100.0)

    def test_bad_checksum_is_rejected(self):
        target, run = self.install(make_zip(), checksum="0" * 64)
        with self.assertRaises(downloader.FfmpegSetupError):
            run()
        self.assertEqual(os.listdir(target), [])

    def test_archive_without_ffprobe_is_rejected(self):
        _, run = self.install(make_zip(tools=("ffmpeg.exe",)))
        with self.assertRaises(downloader.FfmpegSetupError):
            run()

    def test_cancel(self):
        event = threading.Event()
        event.set()
        target, run = self.install(make_zip(), cancel_event=event)
        with self.assertRaises(downloader.Cancelled):
            run()
        self.assertEqual(os.listdir(target), [])

    def test_find_ffmpeg_prefers_local_copy(self):
        from unittest import mock

        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        for tool in downloader.FFMPEG_TOOLS:
            open(os.path.join(folder, tool), "wb").close()
        with mock.patch.object(downloader, "ffmpeg_install_dir", return_value=folder):
            self.assertEqual(downloader.find_ffmpeg(), folder)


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
