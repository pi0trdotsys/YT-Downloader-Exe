import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

try:
    import tkinter as tk
except ImportError:  # Python built without Tk
    tk = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load_gui():
    spec = importlib.util.spec_from_file_location(
        "yt_gui", os.path.join(ROOT, "yt-downloader-GUI.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipIf(tk is None, "tkinter is not installed")
class GuiSmokeTests(unittest.TestCase):
    def setUp(self):
        self.gui = load_gui()
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        patcher = mock.patch.object(
            self.gui.settings, "settings_path",
            return_value=os.path.join(self.tmp, "settings.json"),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        try:
            self.root = tk.Tk()
        except tk.TclError as e:  # headless machine without a display
            self.skipTest(f"no display: {e}")
        self.addCleanup(self.root.destroy)
        self.app = self.gui.App(self.root)

    def test_empty_url_shows_message(self):
        self.app.start_download()
        self.assertIn("Paste a YouTube link", self.app.status_label.cget("text"))
        self.assertFalse(self.app.busy)

    def test_progress_event_updates_widgets(self):
        self.app.events.put(("progress", (42.0, 2 * 1048576, 5)))
        self.app.poll_events()
        self.assertEqual(self.app.percent_label.cget("text"), "42%")
        self.assertEqual(self.app.progress_bar.value, 42.0)

    def test_done_event_resets_ui(self):
        self.app._set_busy(True)
        self.app.finish("done", "Some title")
        self.assertFalse(self.app.busy)
        self.assertIn("Saved: Some title", self.app.status_label.cget("text"))

    def test_error_event_is_shown_inline(self):
        self.app._set_busy(True)
        self.app.finish("error", "ERROR: boom")
        self.assertEqual(self.app.status_label.cget("text"), "boom")

    def test_invalid_link_is_flagged_while_typing(self):
        self.app.url_var.set("not a link")
        self.assertIn("doesn't look like a link", self.app.info_label.cget("text"))
        self.assertEqual(str(self.app.url_entry.cget("highlightbackground")), self.gui.ERROR)
        self.app.start_download()
        self.assertFalse(self.app.busy)
        self.app.url_var.set("")
        self.assertEqual(str(self.app.url_entry.cget("highlightbackground")), self.gui.BORDER)

    def test_quality_options_follow_format_and_are_remembered(self):
        app = self.app
        app.format_var.set("mp4")
        self.assertEqual(app.quality_toggle.values, list(self.gui.downloader.MP4_QUALITIES))
        app.quality_var.set("720")
        app.format_var.set("mp3")
        self.assertEqual(app.quality_toggle.values, list(self.gui.downloader.MP3_QUALITIES))
        self.assertEqual(app.quality_var.get(), "192")
        app.quality_var.set("320")
        app.format_var.set("mp4")
        self.assertEqual(app.quality_var.get(), "720")  # remembered per format

    def test_settings_are_saved_and_restored(self):
        self.app.format_var.set("mp4")
        self.app.quality_var.set("480")
        self.app.save_settings()
        second = self.gui.App(tk.Toplevel(self.root))
        self.assertEqual(second.format_var.get(), "mp4")
        self.assertEqual(second.quality_var.get(), "480")

    def test_preview_shows_title_and_ignores_stale_results(self):
        app = self.app
        app.url_var.set("youtu.be/abc")
        token = app.info_token
        app.show_info(token - 1, {"title": "Old", "duration": 5, "uploader": ""})
        self.assertNotIn("Old", app.info_label.cget("text"))
        app.show_info(token, {"title": "My clip", "duration": 125, "uploader": "Me"})
        text = app.info_label.cget("text")
        self.assertIn("My clip", text)
        self.assertIn("2:05", text)

    def test_clipboard_youtube_link_is_prefilled(self):
        app = self.app
        with mock.patch.object(app, "_clipboard_text", return_value="https://youtu.be/xyz"):
            app.maybe_prefill_from_clipboard()
        self.assertEqual(app.url_var.get(), "https://youtu.be/xyz")
        app.url_var.set("")
        with mock.patch.object(app, "_clipboard_text", return_value="just some text"):
            app.maybe_prefill_from_clipboard()
        self.assertEqual(app.url_var.get(), "")


if __name__ == "__main__":
    unittest.main()
