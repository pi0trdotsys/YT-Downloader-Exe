"""Download logic shared by the GUI (no Tkinter imports here)."""

import os
import sys

import yt_dlp

FORMATS = ("mp3", "mp4")


def resource_path(name):
    """Path to a bundled resource, works from source and from a PyInstaller exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def default_output_dir():
    downloads = os.path.join(os.path.expanduser("~"), "Downloads")
    return downloads if os.path.isdir(downloads) else os.getcwd()


def find_cookies():
    """Return cookies.txt next to the exe/script or in the CWD, if present."""
    exe_dir = os.path.dirname(sys.executable if getattr(sys, "frozen", False)
                              else os.path.abspath(__file__))
    for folder in (exe_dir, os.getcwd()):
        path = os.path.join(folder, "cookies.txt")
        if os.path.isfile(path):
            return path
    return None


def build_options(format_choice, output_dir, cookies=None, progress_hook=None):
    if format_choice not in FORMATS:
        raise ValueError(f"Invalid format {format_choice!r}, expected one of {FORMATS}")

    opts = {
        "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
        "noprogress": True,
        "quiet": True,
        "no_warnings": True,
    }
    if format_choice == "mp3":
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]
    else:
        opts["format"] = "bestvideo+bestaudio/best"
    if cookies:
        opts["cookiefile"] = cookies
    if progress_hook:
        opts["progress_hooks"] = [progress_hook]
    return opts


def progress_from_hook(d):
    """Turn a yt-dlp progress dict into (percent, speed_bytes_per_s, eta_s)."""
    total = d.get("total_bytes") or d.get("total_bytes_estimate")
    done = d.get("downloaded_bytes") or 0
    percent = min(100.0, done * 100.0 / total) if total else 0.0
    return percent, d.get("speed"), d.get("eta")


def format_speed(speed):
    if not speed:
        return "N/A"
    return f"{speed / (1024 * 1024):.2f} MiB/s"


def download(url, format_choice, output_dir, cookies=None, on_progress=None):
    """Download `url` and return its title.

    `on_progress(percent, speed, eta)` is called from the calling thread's
    yt-dlp hook; the caller is responsible for getting it safely to the UI.
    """

    def hook(d):
        if on_progress and d.get("status") == "downloading":
            on_progress(*progress_from_hook(d))

    opts = build_options(format_choice, output_dir, cookies, hook)
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
    return (info or {}).get("title", "video")
