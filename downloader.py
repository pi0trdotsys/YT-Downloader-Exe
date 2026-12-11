"""Download logic shared by the GUI (no Tkinter imports here)."""

import os
import sys

import yt_dlp

FORMATS = ("mp3", "mp4")


class Cancelled(Exception):
    """Raised when the caller asked to stop a running download."""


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


def build_options(
    format_choice, output_dir, cookies=None, progress_hook=None, postprocessor_hook=None
):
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
    if postprocessor_hook:
        opts["postprocessor_hooks"] = [postprocessor_hook]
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


def download(
    url,
    format_choice,
    output_dir,
    cookies=None,
    on_progress=None,
    on_status=None,
    cancel_event=None,
):
    """Download `url` and return its title.

    Callbacks run in the calling thread; the caller must hand their data to
    the UI safely. `on_progress(percent, speed, eta)` fires while downloading,
    `on_status(text)` when merging/converting starts. Setting `cancel_event`
    (a threading.Event) aborts the download and raises `Cancelled`.
    """

    def check_cancel():
        if cancel_event is not None and cancel_event.is_set():
            raise Cancelled()

    def hook(d):
        check_cancel()
        if d.get("status") == "downloading" and on_progress:
            on_progress(*progress_from_hook(d))

    def pp_hook(d):
        check_cancel()
        if d.get("status") == "started" and on_status:
            on_status("Processing (merging / converting)...")

    opts = build_options(format_choice, output_dir, cookies, hook, pp_hook)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception:
        # yt-dlp may wrap our exception; the event is the source of truth.
        if cancel_event is not None and cancel_event.is_set():
            raise Cancelled() from None
        raise
    return (info or {}).get("title", "video")
