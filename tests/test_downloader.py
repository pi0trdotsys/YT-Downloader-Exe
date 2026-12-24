import hashlib
import http.server
import io
import json
import os
import shutil
import sys
import tarfile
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


def make_zip(tools=downloader.FFMPEG_TOOLS):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for tool in tools:
            zf.writestr(f"ffmpeg-x/bin/{tool}", b"binary:" + tool.encode())
        zf.writestr("ffmpeg-x/../evil.txt", b"never extracted")
    return buf.getvalue()


def make_tar_xz(tools=downloader.FFMPEG_TOOLS):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:xz") as tf:
        for tool in tools:
            data = b"binary:" + tool.encode()
            info = tarfile.TarInfo(f"ffmpeg-x/bin/{tool}")
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


class LocalServerTestCase(unittest.TestCase):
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


class FfmpegInstallTests(LocalServerTestCase):
    NAME = "test-build.zip"

    def install(self, archive, checksum=None, name=None, **kwargs):
        name = name or self.NAME
        digest = checksum or hashlib.sha256(archive).hexdigest()
        url = self.serve({name: archive,
                          "checksums.sha256": f"{digest}  {name}\n".encode()})
        target = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, target, True)
        return target, lambda: downloader.install_ffmpeg(
            base_url=url, target_dir=target, archive_name=name, **kwargs
        )

    def test_installs_only_the_two_tools(self):
        calls = []
        _, run = self.install(make_zip(), on_progress=lambda *a: calls.append(a))
        result = run()
        self.assertEqual(sorted(os.listdir(result)), sorted(downloader.FFMPEG_TOOLS))
        self.assertTrue(calls and calls[-1][0] == 100.0)

    def test_installs_from_tar_xz(self):
        _, run = self.install(make_tar_xz(), name="test-build.tar.xz")
        result = run()
        self.assertEqual(sorted(os.listdir(result)), sorted(downloader.FFMPEG_TOOLS))

    def test_tar_xz_without_ffprobe_is_rejected(self):
        _, run = self.install(make_tar_xz(tools=downloader.FFMPEG_TOOLS[:1]),
                              name="test-build.tar.xz")
        with self.assertRaises(downloader.FfmpegSetupError):
            run()

    def test_macos_has_no_auto_download(self):
        from unittest import mock

        with mock.patch.object(downloader.sys, "platform", "darwin"):
            self.assertIsNone(downloader._ffmpeg_archive_name())
            with self.assertRaises(downloader.FfmpegSetupError) as ctx:
                downloader.install_ffmpeg()
        self.assertIn("brew install ffmpeg", str(ctx.exception))

    def test_archive_names_per_platform(self):
        from unittest import mock

        cases = [
            ("win32", "AMD64", "ffmpeg-master-latest-win64-gpl.zip"),
            ("win32", "ARM64", "ffmpeg-master-latest-winarm64-gpl.zip"),
            ("linux", "x86_64", "ffmpeg-master-latest-linux64-gpl.tar.xz"),
            ("linux", "aarch64", "ffmpeg-master-latest-linuxarm64-gpl.tar.xz"),
            ("linux", "riscv64", None),
        ]
        for plat, machine, expected in cases:
            with mock.patch.object(downloader.sys, "platform", plat), \
                    mock.patch.object(downloader.platform, "machine", return_value=machine):
                self.assertEqual(downloader._ffmpeg_archive_name(), expected, (plat, machine))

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


class YtDlpUpdateTests(LocalServerTestCase):
    def check(self, latest, ours):
        from unittest import mock

        url = self.serve({"json": json.dumps({"info": {"version": latest}}).encode()}) + "json"
        with mock.patch.object(downloader.yt_dlp.version, "__version__", ours):
            return downloader.newer_yt_dlp(url)

    def test_newer_release_is_returned(self):
        self.assertEqual(self.check("2026.12.12", "2025.01.15"), "2026.12.12")
        self.assertEqual(self.check("2025.10.1", "2025.09.30"), "2025.10.1")
        self.assertEqual(self.check("2025.1.15.1", "2025.01.15"), "2025.1.15.1")

    def test_same_version_without_leading_zeros_is_not_newer(self):
        self.assertIsNone(self.check("2025.1.15", "2025.01.15"))

    def test_nightly_build_is_not_reported_as_old(self):
        self.assertIsNone(self.check("2025.1.15", "2025.01.20.232323"))

    def test_no_connection_raises(self):
        with self.assertRaises(downloader.yt_dlp.utils.YoutubeDLError):
            downloader.newer_yt_dlp("http://127.0.0.1:1/json")


class AppUpdateTests(LocalServerTestCase):
    def check(self, tag, ours):
        from unittest import mock

        url = self.serve({"latest": json.dumps({"tag_name": tag}).encode()}) + "latest"
        with mock.patch.object(downloader.version, "APP_VERSION", ours):
            return downloader.newer_app(url)

    def test_newer_release_is_returned_without_the_v(self):
        self.assertEqual(self.check("v1.10.0", "1.9.2"), "1.10.0")

    def test_same_or_older_release_is_ignored(self):
        self.assertIsNone(self.check("v1.2.0", "1.2.0"))
        self.assertIsNone(self.check("v1.1.0", "1.2.0"))

    def test_running_from_source_asks_nothing(self):
        self.assertIsNone(downloader.newer_app("http://127.0.0.1:1/latest"))


class QualityAndUrlTests(unittest.TestCase):
    def test_mp3_quality(self):
        opts = downloader.build_options("mp3", "out", quality="320")
        self.assertEqual(opts["postprocessors"][0]["preferredquality"], "320")

    def test_mp4_height_cap_and_container(self):
        opts = downloader.build_options("mp4", "out", quality="720")
        self.assertIn("height<=?720", opts["format"])
        self.assertEqual(opts["merge_output_format"], "mp4")
        best = downloader.build_options("mp4", "out")
        self.assertNotIn("height", best["format"])

    def test_format_selectors_are_valid_for_yt_dlp(self):
        for quality in downloader.MP4_QUALITIES:
            opts = downloader.build_options("mp4", "out", quality=quality)
            with downloader.yt_dlp.YoutubeDL({"quiet": True}) as ydl:
                self.assertTrue(callable(ydl.build_format_selector(opts["format"])))

    def test_invalid_quality(self):
        with self.assertRaises(ValueError):
            downloader.build_options("mp3", "out", quality="720")
        with self.assertRaises(ValueError):
            downloader.build_options("mp4", "out", quality="320")

    def test_playlists_are_never_expanded(self):
        self.assertTrue(downloader.build_options("mp4", "out")["noplaylist"])

    def test_looks_like_url(self):
        for good in ("https://www.youtube.com/watch?v=abc", "youtu.be/abc",
                     "http://example.org/a.mp4", "https://x.com:8080/p?q=1#f",
                     "http://127.0.0.1:8000/clip.mp4", "localhost:3000/x"):
            self.assertTrue(downloader.looks_like_url(good), good)
        for bad in ("", "hello", "not a link", "https://", "foo.", "a b.com"):
            self.assertFalse(downloader.looks_like_url(bad), bad)

    def test_normalize_url(self):
        self.assertEqual(downloader.normalize_url(" youtu.be/abc "), "https://youtu.be/abc")
        self.assertEqual(downloader.normalize_url("http://a.io/x"), "http://a.io/x")

    def test_is_youtube_url(self):
        self.assertTrue(downloader.is_youtube_url("https://music.youtube.com/watch?v=1"))
        self.assertTrue(downloader.is_youtube_url("youtu.be/xyz"))
        self.assertFalse(downloader.is_youtube_url("https://notyoutube.com/x"))
        self.assertFalse(downloader.is_youtube_url("random text"))

    def test_format_duration(self):
        self.assertEqual(downloader.format_duration(None), "")
        self.assertEqual(downloader.format_duration(75), "1:15")
        self.assertEqual(downloader.format_duration(3725), "1:02:05")

    def test_fetch_info(self):
        from unittest import mock

        class FakeYDL:
            def __init__(self, opts):
                self.opts = opts

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def extract_info(self, url, download):
                assert download is False
                return {"title": "T", "duration": 61, "channel": "Chan"}

        with mock.patch.object(downloader.yt_dlp, "YoutubeDL", FakeYDL):
            self.assertEqual(downloader.fetch_info("u"),
                             {"title": "T", "duration": 61, "uploader": "Chan"})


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
