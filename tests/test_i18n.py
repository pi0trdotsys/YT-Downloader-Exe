import os
import re
import string
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "YT-downloader"))

import yt  # noqa: E402

import downloader  # noqa: E402
import i18n  # noqa: E402

SOURCES = ("yt-downloader-GUI.py", "downloader.py", "settings.py", "YT-downloader/yt.py")


def source(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def fields(text):
    return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)


class DictionaryTests(unittest.TestCase):
    def test_every_text_is_complete_in_both_languages(self):
        for key, texts in i18n.TEXTS.items():
            with self.subTest(key):
                self.assertEqual(set(texts), set(i18n.LANGUAGES))
                self.assertTrue(all(text.strip() for text in texts.values()))
                self.assertEqual(fields(texts["en"]), fields(texts["pl"]))

    def test_every_text_is_used_and_exists(self):
        code = "\n".join(source(name) for name in SOURCES)
        for key in re.findall(r"""\bt\(["'](\w+)["']""", code):
            self.assertIn(key, i18n.TEXTS)
        unused = [key for key in i18n.TEXTS if not re.search(rf"""["']{key}["']""", code)]
        self.assertEqual(unused, [])

    def test_no_polish_letters_outside_the_dictionary(self):
        for name in SOURCES:
            self.assertEqual(re.findall(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", source(name)), [], name)


class SystemLanguageTests(unittest.TestCase):
    def linux(self, **environment):
        with (mock.patch.object(i18n.sys, "platform", "linux"),
              mock.patch.dict(os.environ, environment, clear=True)):
            return i18n.system_language()

    def test_linux(self):
        self.assertEqual(self.linux(LANG="pl_PL.UTF-8"), "pl")
        self.assertEqual(self.linux(LANG="de_DE.UTF-8"), "en")
        self.assertEqual(self.linux(LANG="pl_PL.UTF-8", LC_ALL="C.UTF-8"), "en")
        self.assertEqual(self.linux(LANG="en_US.UTF-8", LANGUAGE="pl:en"), "pl")
        self.assertEqual(self.linux(), "en")

    def test_macos(self):
        for answer, expected in (('(\n    "pl-PL",\n    "en-PL"\n)\n', "pl"),
                                 ('(\n    "en-PL",\n    "pl-PL"\n)\n', "en")):
            with (mock.patch.object(i18n.sys, "platform", "darwin"),
                  mock.patch.object(i18n.subprocess, "run") as run):
                run.return_value.stdout = answer
                self.assertEqual(i18n.system_language(), expected)

    def test_windows(self):
        for language_id, expected in ((0x0415, "pl"), (0x0409, "en"), (0x0407, "en")):
            with (mock.patch.object(i18n.sys, "platform", "win32"),
                  mock.patch.object(i18n.ctypes, "windll", create=True) as windll):
                windll.kernel32.GetUserDefaultUILanguage.return_value = language_id
                self.assertEqual(i18n.system_language(), expected)

    def test_real_system_gives_a_supported_language(self):
        self.assertIn(i18n.system_language(), i18n.LANGUAGES)

    def test_choice_wins_over_the_system(self):
        self.addCleanup(i18n.set_language, "en")
        with mock.patch.object(i18n, "system_language", return_value="pl"):
            for choice, expected in (("auto", "pl"), ("en", "en"), ("pl", "pl")):
                i18n.set_language(choice)
                self.assertEqual(i18n.language(), expected)


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, "en")

    def help(self, *argv):
        with mock.patch("sys.stdout") as out, self.assertRaises(SystemExit):
            yt.parse_args([*argv, "--help"])
        return "".join(call.args[0] for call in out.write.call_args_list)

    def test_help_follows_the_language_option(self):
        self.assertIn("folder na pobrany plik", self.help("--lang", "pl"))
        self.assertIn("output directory", self.help("--lang=en"))

    def test_language_chosen_in_the_window_is_used(self):
        with mock.patch.object(yt.settings, "load", return_value={"language": "pl"}):
            yt.parse_args([])
        self.assertEqual(i18n.language(), "pl")

    def test_numbers_and_errors(self):
        i18n.set_language("pl")
        self.assertEqual(downloader.format_speed(2.5 * 1048576), "2,50 MiB/s")
        error = downloader.FfmpegSetupError("ffmpeg_not_in_archive", tool="ffprobe")
        self.assertEqual(str(error), "W archiwum ffmpeg brakuje pliku ffprobe.")
        i18n.set_language("en")
        self.assertEqual(str(error), "ffprobe is missing from the ffmpeg archive.")


if __name__ == "__main__":
    unittest.main()
