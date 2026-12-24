"""Every text of the app in English and Polish, and the choice between them."""

import ctypes
import os
import re
import subprocess
import sys

LANGUAGES = ("en", "pl")
CHOICES = ("auto", "pl", "en")  # what the user can pick; "auto" follows the system

TEXTS = {
    # Window
    "tagline": {
        "en": "Save videos as MP4 or audio as MP3",
        "pl": "Zapisuj filmy jako MP4 albo dźwięk jako MP3",
    },
    "video_link": {"en": "Video link", "pl": "Link do filmu"},
    "paste": {"en": "Paste", "pl": "Wklej"},
    "format": {"en": "Format", "pl": "Format"},
    "quality": {"en": "Quality", "pl": "Jakość"},
    "best": {"en": "Best", "pl": "Maks."},
    "save_to": {"en": "Save to", "pl": "Zapisz w"},
    "download": {"en": "Download", "pl": "Pobierz"},
    "cancel": {"en": "Cancel", "pl": "Anuluj"},
    "open_folder": {"en": "Open folder", "pl": "Otwórz folder"},
    "cut": {"en": "Cut", "pl": "Wytnij"},
    "copy": {"en": "Copy", "pl": "Kopiuj"},
    "select_all": {"en": "Select all", "pl": "Zaznacz wszystko"},
    "footer": {
        "en": "For personal use only  •  ffmpeg is downloaded once on first use",
        "pl": "Tylko do użytku osobistego  •  ffmpeg pobierze się raz, przy pierwszym użyciu",
    },
    "footer_mac": {
        "en": "For personal use only  •  ffmpeg is required (brew install ffmpeg)",
        "pl": "Tylko do użytku osobistego  •  wymaga ffmpeg (brew install ffmpeg)",
    },
    "processing_title": {"en": "Processing", "pl": "Przetwarzanie"},
    # Link preview
    "not_a_link": {
        "en": "That doesn't look like a link.",
        "pl": "To nie wygląda na link.",
    },
    "looking_up": {"en": "Looking up video...", "pl": "Szukam filmu..."},
    "no_preview": {
        "en": "Couldn't preview this link, you can still try.",
        "pl": "Nie udało się podejrzeć tego linku, ale możesz spróbować.",
    },
    # Status
    "ready": {
        "en": "Ready. Paste a link to begin.",
        "pl": "Gotowe. Wklej link, aby zacząć.",
    },
    "paste_first": {
        "en": "Paste a YouTube link first.",
        "pl": "Najpierw wklej link z YouTube.",
    },
    "starting": {"en": "Starting...", "pl": "Zaczynam..."},
    "downloading": {"en": "Downloading...", "pl": "Pobieranie..."},
    "processing": {
        "en": "Processing (merging / converting)...",
        "pl": "Przetwarzanie (łączenie / konwersja)...",
    },
    "setting_up_ffmpeg": {
        "en": "Setting up ffmpeg (one-time download)...",
        "pl": "Przygotowuję ffmpeg (jednorazowe pobieranie)...",
    },
    "cancelling": {"en": "Cancelling...", "pl": "Anulowanie..."},
    "cancelled": {"en": "Cancelled.", "pl": "Anulowano."},
    "saved": {"en": "Saved: {title}", "pl": "Zapisano: {title}"},
    "time_left": {"en": "ETA {seconds}s", "pl": "zostało {seconds} s"},
    "time_left_unknown": {"en": "ETA --", "pl": "zostało --"},
    "speed_unknown": {"en": "N/A", "pl": "b.d."},
    # Newer app or yt-dlp
    "new_app": {
        "en": "Version {latest} is out, you have {current}. "
              "Click here to see what is new and download it.",
        "pl": "Jest nowa wersja {latest}, a masz {current}. "
              "Kliknij tutaj, żeby zobaczyć zmiany i ją pobrać.",
    },
    "update_app": {
        "en": "yt-dlp {latest} is out, this app uses {current}. "
              "If downloads fail, click here to look for a newer app.",
        "pl": "Wyszedł yt-dlp {latest}, a ta aplikacja używa {current}. "
              "Jeśli pobieranie zawodzi, kliknij tutaj i poszukaj nowszej wersji.",
    },
    "update_pip": {
        "en": "yt-dlp {latest} is out, this app uses {current}. "
              "Update it with: pip install -U yt-dlp",
        "pl": "Wyszedł yt-dlp {latest}, a ta aplikacja używa {current}. "
              "Zaktualizuj go: pip install -U yt-dlp",
    },
    # ffmpeg setup errors
    "ffmpeg_missing": {
        "en": "ffmpeg was not found. Install it with your package manager.",
        "pl": "Nie znaleziono ffmpeg. Zainstaluj go menedżerem pakietów.",
    },
    "ffmpeg_missing_mac": {
        "en": "ffmpeg was not found. Install it with Homebrew: brew install ffmpeg",
        "pl": "Nie znaleziono ffmpeg. Zainstaluj go przez Homebrew: brew install ffmpeg",
    },
    "ffmpeg_not_in_archive": {
        "en": "{tool} is missing from the ffmpeg archive.",
        "pl": "W archiwum ffmpeg brakuje pliku {tool}.",
    },
    "ffmpeg_corrupt": {
        "en": "The ffmpeg archive is corrupt.",
        "pl": "Archiwum ffmpeg jest uszkodzone.",
    },
    "ffmpeg_no_checksum": {
        "en": "No checksum published for {archive}.",
        "pl": "Brak opublikowanej sumy kontrolnej dla {archive}.",
    },
    "ffmpeg_download_failed": {
        "en": "Could not download ffmpeg: {error}",
        "pl": "Nie udało się pobrać ffmpeg: {error}",
    },
    "ffmpeg_bad_checksum": {
        "en": "Downloaded ffmpeg failed its checksum check.",
        "pl": "Pobrany ffmpeg ma niezgodną sumę kontrolną.",
    },
    # Console version
    "cli_description": {
        "en": "Download YouTube video as mp3/mp4.",
        "pl": "Pobiera film z YouTube jako mp3 lub mp4.",
    },
    "cli_arguments": {"en": "arguments", "pl": "argumenty"},
    "cli_options": {"en": "options", "pl": "opcje"},
    "cli_help_url": {
        "en": "video URL (asked interactively if omitted)",
        "pl": "link do filmu (bez niego program o niego zapyta)",
    },
    "cli_help_help": {"en": "show this help and exit", "pl": "pokaż tę pomoc i zakończ"},
    "cli_help_format": {"en": "output format", "pl": "format pliku"},
    "cli_help_output": {"en": "output directory", "pl": "folder na pobrany plik"},
    "cli_help_lang": {
        "en": "language of the messages (default: as in the window, or the system language)",
        "pl": "język komunikatów (domyślnie jak w oknie albo język systemu)",
    },
    "cli_ask_url": {"en": "Enter video URL: ", "pl": "Podaj link do filmu: "},
    "cli_ask_format": {
        "en": "Choose format (mp3/mp4): ",
        "pl": "Wybierz format (mp3/mp4): ",
    },
    "cli_no_url": {"en": "URL cannot be empty.", "pl": "Link nie może być pusty."},
    "cli_bad_format": {
        "en": "Invalid format. Choose one of: {formats}.",
        "pl": "Nieprawidłowy format. Do wyboru: {formats}.",
    },
    "cli_progress": {
        "en": "Downloading: {percent}% | {speed} | {time_left}",
        "pl": "Pobieranie: {percent}% | {speed} | {time_left}",
    },
    "cli_ffmpeg": {
        "en": "ffmpeg not found. Downloading it (one-time setup)...",
        "pl": "Nie znaleziono ffmpeg. Pobieram go (tylko za pierwszym razem)...",
    },
    "cli_error": {"en": "Download error: {error}", "pl": "Błąd pobierania: {error}"},
    "cli_done": {"en": "Downloaded: {title}", "pl": "Pobrano: {title}"},
}


def _windows_language():
    # The low 10 bits are the language, 0x15 is Polish.
    return "pl" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x15 else "en"


def _mac_languages():
    """Languages from System Settings; apps started from Finder get no LANG."""
    result = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleLanguages"],
                            capture_output=True, text=True, timeout=5)
    return re.findall(r"[A-Za-z]{2,3}(?:-\w+)*", result.stdout)


def _environment_languages():
    locale = next((os.environ[name] for name in ("LC_ALL", "LC_MESSAGES", "LANG")
                   if os.environ.get(name)), "")
    if locale.split(".")[0] in ("", "C", "POSIX"):
        return []
    return [*filter(None, os.environ.get("LANGUAGE", "").split(":")), locale]


def system_language():
    """"pl" when the system is in Polish, "en" for every other language."""
    try:
        if sys.platform == "win32":
            return _windows_language()
        languages = _mac_languages() if sys.platform == "darwin" else []
        languages = languages or _environment_languages()
    except (AttributeError, OSError, subprocess.SubprocessError):
        return "en"
    return "pl" if languages and re.match(r"pl\b|pl_", languages[0], re.IGNORECASE) else "en"


_current = "en"


def set_language(choice):
    """Use "pl", "en" or, for anything else, the language of the system."""
    global _current
    _current = choice if choice in LANGUAGES else system_language()


def language():
    return _current


def t(key, **params):
    return TEXTS[key][_current].format(**params)


def decimal(value, digits):
    text = f"{value:.{digits}f}"
    return text.replace(".", ",") if _current == "pl" else text
