import importlib.util
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

try:
    import tkinter as tk
except ImportError:  # Python built without Tk
    tk = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import i18n  # noqa: E402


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
        self.set_newer_yt_dlp(return_value=None)  # tests never ask PyPI
        self.set_newer("newer_app", return_value=None)  # or GitHub
        system = mock.patch.object(i18n, "system_language", return_value="en")
        system.start()
        self.addCleanup(system.stop)
        self.addCleanup(i18n.set_language, "en")
        try:
            self.root = tk.Tk()
        except tk.TclError as e:  # headless machine without a display
            self.skipTest(f"no display: {e}")
        self.addCleanup(self.root.destroy)
        self.app = self.gui.App(self.root)

    def set_newer_yt_dlp(self, **kwargs):
        self.set_newer("newer_yt_dlp", **kwargs)

    def set_newer(self, name, **kwargs):
        patcher = mock.patch.object(self.gui.downloader, name, **kwargs)
        patcher.start()
        self.addCleanup(patcher.stop)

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

    def widget_texts(self):
        """Everything the window says, apart from the language toggle and the user's folder."""
        texts, waiting = [self.root.title()], [self.root]
        while waiting:
            widget = waiting.pop()
            waiting += widget.winfo_children()
            if widget in (self.app.language_toggle, self.app.folder_button):
                continue
            if isinstance(widget, tk.Label):
                texts.append(widget.cget("text"))
            elif isinstance(widget, tk.Canvas):
                texts += [widget.itemcget(item, "text") for item in widget.find_all()
                          if widget.type(item) == "text"]
            elif isinstance(widget, tk.Menu):
                texts += [widget.entrycget(i, "label") for i in range(widget.index("end") + 1)
                          if widget.type(i) == "command"]
        return texts

    def test_language_changes_every_text_at_once(self):
        app = self.app
        app.format_var.set("mp4")
        app.url_var.set("not a link")
        app.show_update_notice("2099.1.1")
        english = self.widget_texts()
        app.language_var.set("pl")
        polish = self.widget_texts()
        same = {"YT Downloader", "FORMAT", "NullPointer Studio", "MP3", "MP4", "0%", "",
                "1080P", "720P", "480P"}
        self.assertEqual({a for a, b in zip(english, polish, strict=True) if a == b}, same)
        self.assertIn("Pobierz", polish)
        self.assertIn("MAKS.", polish)
        self.assertIn("Zaznacz wszystko", polish)
        app.language_var.set("auto")  # the system is in English here
        self.assertEqual(self.widget_texts(), english)

    def test_language_changes_during_a_download(self):
        app = self.app
        app._set_busy(True)
        app.show_progress(42.0, 2.5 * 1048576, 5)
        app.language_var.set("pl")
        self.assertEqual(app.main_button.itemcget(app.main_button.label, "text"), "Anuluj")
        self.assertEqual(app.status_label.cget("text"), "Pobieranie...")
        self.assertEqual(app.detail_label.cget("text"), "2,50 MiB/s   •   zostało 5 s")
        self.assertEqual(app.percent_label.cget("text"), "42%")
        self.assertEqual(self.root.title(), "42% - YT Downloader")

    def test_language_is_remembered(self):
        self.app.language_var.set("pl")
        second = self.gui.App(tk.Toplevel(self.root))
        self.assertEqual(second.language_var.get(), "pl")
        self.assertIn("Wklej link", second.status_label.cget("text"))

    def test_texts_fit_in_both_languages(self):
        app = self.app
        app.format_var.set("mp4")
        app._set_busy(True)
        app.show_progress(100.0, 999.99 * 1048576, 99999)
        app.show_update_notice("2099.1.1")
        app.open_label.pack(side="right")
        for language in ("en", "pl"):
            app.language_var.set(language)
            for key in ("setting_up_ffmpeg", "ready"):
                app._set_status(lambda key=key: i18n.t(key))
                self.root.update_idletasks()
                self.assertLessEqual(self.root.winfo_reqwidth(), self.gui.px(self.gui.WIDTH))
            for toggle in (app.quality_toggle, app.language_toggle, app.format_toggle):
                cell = toggle.w / len(toggle.values)
                for item in toggle.find_all():
                    if toggle.type(item) == "text":
                        left, _top, right, _bottom = toggle.bbox(item)
                        self.assertLessEqual(right - left, cell - 2 * self.gui.px(4))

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

    def test_newer_yt_dlp_adds_a_line_below_the_footer(self):
        app = self.app
        self.assertEqual(app.update_label.winfo_manager(), "")
        before = self.root.winfo_reqheight()
        app.events.put(("yt-dlp", "2099.1.1"))
        with mock.patch.object(self.root, "geometry") as geometry:
            app.poll_events()
        self.assertEqual(app.update_label.winfo_manager(), "pack")
        self.assertIn("2099.1.1", app.update_label.cget("text"))
        self.assertIn(self.gui.downloader.yt_dlp_version(), app.update_label.cget("text"))
        # The window has a fixed size, so it must grow by the new line.
        after = self.root.winfo_reqheight()
        self.assertGreater(after, before)
        geometry.assert_called_once_with(f"{self.gui.px(self.gui.WIDTH)}x{after}")

    def test_nothing_is_wider_than_the_window(self):
        self.app.show_update_notice("2099.1.1")
        self.root.update_idletasks()
        self.assertLessEqual(self.root.winfo_reqwidth(), self.gui.px(self.gui.WIDTH))

    def test_update_advice_depends_on_how_the_app_runs(self):
        self.app.show_update_notice("2099.1.1")
        self.assertIn("pip install -U yt-dlp", self.app.update_label.cget("text"))
        with mock.patch.object(self.gui.sys, "frozen", True, create=True):
            self.app.show_update_notice("2099.1.1")
        self.assertNotIn("pip", self.app.update_label.cget("text"))

    def test_window_opens_before_the_update_check_answers(self):
        window_is_open = threading.Event()
        self.set_newer_yt_dlp(
            side_effect=lambda: "2099.1.1" if window_is_open.wait(10) else None
        )
        app = self.gui.App(tk.Toplevel(self.root))
        window_is_open.set()
        self.assertEqual(app.events.get(timeout=10), ("yt-dlp", "2099.1.1"))

    def test_failed_update_check_is_silent(self):
        self.set_newer_yt_dlp(side_effect=OSError("no network"))
        self.app.check_yt_dlp()
        self.assertTrue(self.app.events.empty())

    def test_newer_app_comes_before_a_newer_yt_dlp(self):
        self.set_newer("newer_app", return_value="99.0.0")
        self.set_newer_yt_dlp(return_value="2099.1.1")
        self.app.check_yt_dlp()
        self.assertEqual(self.app.events.get_nowait(), ("app", "99.0.0"))
        self.assertTrue(self.app.events.empty())

    def test_failed_app_check_still_looks_for_yt_dlp(self):
        self.set_newer("newer_app", side_effect=OSError("GitHub limit"))
        self.set_newer_yt_dlp(return_value="2099.1.1")
        self.app.check_yt_dlp()
        self.assertEqual(self.app.events.get_nowait(), ("yt-dlp", "2099.1.1"))

    def test_newer_app_opens_the_releases_page(self):
        app = self.app
        with mock.patch.object(self.gui.version, "APP_VERSION", "1.2.0"):
            app.events.put(("app", "99.0.0"))
            app.poll_events()
        text = app.update_label.cget("text")
        self.assertIn("99.0.0", text)
        self.assertIn("1.2.0", text)
        self.assertEqual(str(app.update_label.cget("cursor")), "hand2")
        self.root.update_idletasks()
        self.assertLessEqual(self.root.winfo_reqwidth(), self.gui.px(self.gui.WIDTH))

    def test_clipboard_youtube_link_is_prefilled(self):
        app = self.app
        with mock.patch.object(app, "_clipboard_text", return_value="https://youtu.be/xyz"):
            app.maybe_prefill_from_clipboard()
        self.assertEqual(app.url_var.get(), "https://youtu.be/xyz")
        app.url_var.set("")
        with mock.patch.object(app, "_clipboard_text", return_value="just some text"):
            app.maybe_prefill_from_clipboard()
        self.assertEqual(app.url_var.get(), "")

    def seconds_until_closed(self, screen):
        self.root.after(10_000, screen.destroy)  # do not wait forever if it stays open
        begin = time.perf_counter()
        self.root.wait_window(screen)
        return time.perf_counter() - begin

    def test_start_screen_closes_by_itself(self):
        screen = self.gui.StartScreen(self.root, self.app.logo)
        self.assertLess(self.seconds_until_closed(screen), 5)
        self.assertIsNotNone(screen.started)  # it was really shown

    def test_start_screen_closes_after_a_drawing_error(self):
        screen = self.gui.StartScreen(self.root, self.app.logo)
        with (mock.patch.object(screen, "draw", side_effect=ValueError("boom")),
              mock.patch.object(self.root, "report_callback_exception") as report):
            self.assertLess(self.seconds_until_closed(screen), 5)
        report.assert_called()

    def test_click_or_key_closes_the_start_screen(self):
        screen = self.gui.StartScreen(self.root, self.app.logo)
        screen.DURATION = 60_000
        self.assertIn("close", self.root.bind_all("<Key>"))
        # Click on the first frame, when the window is certainly open.
        with mock.patch.object(screen, "draw",
                               side_effect=lambda _ms: screen.event_generate("<Button-1>")):
            self.assertLess(self.seconds_until_closed(screen), 5)
        self.assertEqual(self.root.bind_all("<Key>"), "")

    def test_start_screen_ends_on_the_header_logo(self):
        logo = self.app.logo
        screen = self.gui.StartScreen(self.root, logo)
        self.root.update_idletasks()
        screen.draw(screen.DURATION)
        offset = (logo.winfo_rootx() - screen.winfo_rootx(),
                  logo.winfo_rooty() - screen.winfo_rooty())
        play = logo.coords(logo.find_all()[-1])
        for i, value in enumerate(screen.coords(screen.arrow)):
            self.assertAlmostEqual(value, play[i] + offset[i % 2], delta=1)

    def test_animation_setting_can_be_read(self):
        self.assertIsInstance(self.gui.animations_enabled(), bool)


if __name__ == "__main__":
    unittest.main()
