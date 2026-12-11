import importlib.util
import os
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
