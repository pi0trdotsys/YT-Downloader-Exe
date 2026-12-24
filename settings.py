"""Tiny JSON settings store (last format, quality, folder and language)."""

import json
import os
import sys

import downloader
import i18n

DEFAULTS = {
    "format": "mp3",
    "quality_mp3": downloader.DEFAULT_QUALITY["mp3"],
    "quality_mp4": downloader.DEFAULT_QUALITY["mp4"],
    "output_dir": "",
    "language": "auto",
}


def settings_path():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
            os.path.expanduser("~"), ".config"
        )
    return os.path.join(base, "YT-Downloader", "settings.json")


def _valid(key, value):
    if key == "format":
        return value in downloader.FORMATS
    if key == "quality_mp3":
        return value in downloader.MP3_QUALITIES
    if key == "quality_mp4":
        return value in downloader.MP4_QUALITIES
    if key == "output_dir":
        return isinstance(value, str) and (value == "" or os.path.isdir(value))
    if key == "language":
        return value in i18n.CHOICES
    return False


def load():
    """Saved settings merged over defaults; anything missing or invalid is ignored."""
    result = dict(DEFAULTS)
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return result
    if isinstance(data, dict):
        for key in DEFAULTS:
            if key in data and _valid(key, data[key]):
                result[key] = data[key]
    return result


def save(values):
    """Best effort: failing to save settings must never break the app."""
    path = settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({k: values[k] for k in DEFAULTS if k in values}, f, indent=2)
        os.replace(tmp, path)
    except OSError:
        pass
