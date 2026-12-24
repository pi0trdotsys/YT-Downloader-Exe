"""Download logic shared by the GUI (no Tkinter imports here)."""

import hashlib
import json
import lzma
import os
import platform
import re
import shutil
import sys
import tarfile
import time
import urllib.request
import zipfile

import yt_dlp

import version
from i18n import decimal, t

FORMATS = ("mp3", "mp4")
MP3_QUALITIES = ("128", "192", "320")  # kbps
MP4_QUALITIES = ("best", "1080", "720", "480")  # max height in pixels
DEFAULT_QUALITY = {"mp3": "192", "mp4": "best"}


FFMPEG_RELEASE_URL = "https://github.com/yt-dlp/FFmpeg-Builds/releases/latest/download/"
FFMPEG_TOOLS = (
    ("ffmpeg.exe", "ffprobe.exe") if sys.platform == "win32" else ("ffmpeg", "ffprobe")
)
# GUI apps started from Finder/launchers often miss Homebrew in PATH.
EXTRA_BIN_DIRS = ("/opt/homebrew/bin", "/usr/local/bin")
YT_DLP_PYPI_URL = "https://pypi.org/pypi/yt-dlp/json"
APP_RELEASE_URL = "https://api.github.com/repos/pi0trdotsys/YT-Downloader-Exe/releases/latest"


class Cancelled(Exception):
    """Raised when the caller asked to stop a running download."""


class FfmpegSetupError(Exception):
    """ffmpeg could not be downloaded or verified. Its text follows the chosen language."""

    def __init__(self, key, **params):
        super().__init__(key, params)
        self.key, self.params = key, params

    def __str__(self):
        return t(self.key, **self.params)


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


def yt_dlp_version():
    """Version of the yt-dlp in use (the executables have it built in)."""
    return yt_dlp.version.__version__


def _version_numbers(version):
    """"2026.01.05" and "2026.1.5" both give (2026, 1, 5)."""
    match = re.match(r"\d+(\.\d+)*", version)
    return tuple(int(n) for n in match.group().split(".")) if match else ()


def _fetch_json(url):
    opts = {"quiet": True, "no_warnings": True, "socket_timeout": 10}
    with yt_dlp.YoutubeDL(opts, auto_init=False) as ydl, ydl.urlopen(url) as response:
        return json.load(response)


def newer_app(url=APP_RELEASE_URL):
    """Latest release of this app if it is newer than the running one, else None.

    A copy run from source has no version, so it asks nothing. Raises like newer_yt_dlp.
    """
    if not version.APP_VERSION:
        return None
    latest = _fetch_json(url)["tag_name"].removeprefix("v")
    return latest if _version_numbers(latest) > _version_numbers(version.APP_VERSION) else None


def newer_yt_dlp(url=YT_DLP_PYPI_URL):
    """Latest yt-dlp release if it is newer than the one in use, else None.

    Uses yt-dlp's own networking, so proxies and certificates work as they do for
    downloads. Raises if PyPI cannot be reached or its answer makes no sense.
    """
    latest = _fetch_json(url)["info"]["version"]
    return latest if _version_numbers(latest) > _version_numbers(yt_dlp_version()) else None


def ffmpeg_install_dir():
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(
            os.path.expanduser("~"), ".local", "share"
        )
    return os.path.join(base, "YT-Downloader", "ffmpeg")


def find_ffmpeg():
    """Directory holding ffmpeg and ffprobe (our own copy first, then PATH), or None."""
    local = ffmpeg_install_dir()
    if all(os.path.isfile(os.path.join(local, tool)) for tool in FFMPEG_TOOLS):
        return local
    search = os.pathsep.join([os.environ.get("PATH", ""), *EXTRA_BIN_DIRS])
    ffmpeg = shutil.which("ffmpeg", path=search)
    ffprobe = shutil.which("ffprobe", path=search)
    if ffmpeg and ffprobe and os.path.dirname(ffmpeg) == os.path.dirname(ffprobe):
        return os.path.dirname(ffmpeg)
    return None


def _ffmpeg_archive_name():
    """Name of the official build for this OS/CPU, or None if there is none."""
    machine = platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    if sys.platform == "win32":
        return f"ffmpeg-master-latest-{'winarm64' if arm else 'win64'}-gpl.zip"
    if sys.platform.startswith("linux") and (arm or machine in ("x86_64", "amd64")):
        return f"ffmpeg-master-latest-{'linuxarm64' if arm else 'linux64'}-gpl.tar.xz"
    return None


def _extract_tools(archive, archive_name, target_dir):
    """Write only ffmpeg and ffprobe from a .zip/.tar.xz build into target_dir."""

    def write(tool, src):
        tmp = os.path.join(target_dir, tool + ".tmp")
        with open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst)
        os.chmod(tmp, 0o755)
        os.replace(tmp, os.path.join(target_dir, tool))

    try:
        if archive_name.endswith(".zip"):
            with zipfile.ZipFile(archive) as zf:
                names = {os.path.basename(n): n for n in zf.namelist()
                         if "/bin/" in n and not n.endswith("/")}
                missing = [t for t in FFMPEG_TOOLS if t not in names]
                if missing:
                    raise FfmpegSetupError("ffmpeg_not_in_archive", tool=missing[0])
                for tool in FFMPEG_TOOLS:
                    with zf.open(names[tool]) as src:
                        write(tool, src)
        else:
            with tarfile.open(archive, "r:xz") as tf:
                members = {os.path.basename(m.name): m for m in tf.getmembers()
                           if m.isfile() and "/bin/" in m.name}
                missing = [t for t in FFMPEG_TOOLS if t not in members]
                if missing:
                    raise FfmpegSetupError("ffmpeg_not_in_archive", tool=missing[0])
                for tool in FFMPEG_TOOLS:
                    src = tf.extractfile(members[tool])
                    write(tool, src)
    except (zipfile.BadZipFile, tarfile.TarError, lzma.LZMAError, EOFError) as e:
        raise FfmpegSetupError("ffmpeg_corrupt") from e


def install_ffmpeg(on_progress=None, cancel_event=None, base_url=None, target_dir=None,
                   archive_name=None):
    """One-time download of ffmpeg + ffprobe into the user's data folder.

    The archive comes from yt-dlp's official FFmpeg-Builds releases and is
    verified against the checksums published next to it. Available on Windows and
    Linux; macOS needs a package manager. Returns the directory with the tools.
    """
    archive_name = archive_name or _ffmpeg_archive_name()
    if archive_name is None:
        raise FfmpegSetupError(
            "ffmpeg_missing_mac" if sys.platform == "darwin" else "ffmpeg_missing"
        )
    base_url = base_url or FFMPEG_RELEASE_URL
    target_dir = target_dir or ffmpeg_install_dir()
    os.makedirs(target_dir, exist_ok=True)
    part = os.path.join(target_dir, archive_name + ".part")

    def check_cancel():
        if cancel_event is not None and cancel_event.is_set():
            raise Cancelled()

    try:
        try:
            with urllib.request.urlopen(base_url + "checksums.sha256", timeout=30) as r:
                lines = r.read().decode("utf-8", "replace").splitlines()
            expected = next(
                (ln.split()[0].lower() for ln in lines if ln.split()[-1:] == [archive_name]),
                None,
            )
            if not expected:
                raise FfmpegSetupError("ffmpeg_no_checksum", archive=archive_name)

            sha = hashlib.sha256()
            with urllib.request.urlopen(base_url + archive_name, timeout=30) as r, \
                    open(part, "wb") as out:
                total = int(r.headers.get("Content-Length") or 0)
                done, started = 0, time.monotonic()
                while True:
                    check_cancel()
                    chunk = r.read(256 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    sha.update(chunk)
                    done += len(chunk)
                    if on_progress:
                        speed = done / max(time.monotonic() - started, 1e-6)
                        eta = int((total - done) / speed) if total and speed else None
                        on_progress(done * 100.0 / total if total else 0.0, speed, eta)
        except OSError as e:  # URLError, timeouts, disk errors
            raise FfmpegSetupError("ffmpeg_download_failed", error=e) from e

        if sha.hexdigest() != expected:
            raise FfmpegSetupError("ffmpeg_bad_checksum")

        _extract_tools(part, archive_name, target_dir)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return target_dir


def build_options(
    format_choice, output_dir, cookies=None, progress_hook=None, postprocessor_hook=None,
    ffmpeg_dir=None, quality=None,
):
    if format_choice not in FORMATS:
        raise ValueError(f"Invalid format {format_choice!r}, expected one of {FORMATS}")

    quality = quality or DEFAULT_QUALITY[format_choice]
    valid = MP3_QUALITIES if format_choice == "mp3" else MP4_QUALITIES
    if quality not in valid:
        raise ValueError(f"Invalid quality {quality!r} for {format_choice}, expected {valid}")

    opts = {
        "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
        "noplaylist": True,  # a link with &list=... must not pull a whole playlist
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
                "preferredquality": quality,
            }
        ]
    else:
        cap = "" if quality == "best" else f"[height<=?{quality}]"
        opts["format"] = (
            f"bv*{cap}[ext=mp4]+ba[ext=m4a]/b{cap}[ext=mp4]/bv*{cap}+ba/b{cap}"
        )
        opts["merge_output_format"] = "mp4"
    if ffmpeg_dir:
        opts["ffmpeg_location"] = ffmpeg_dir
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
        return t("speed_unknown")
    return f"{decimal(speed / (1024 * 1024), 2)} MiB/s"


def format_time_left(seconds):
    return t("time_left_unknown") if seconds is None else t("time_left", seconds=seconds)


_URL_RE = re.compile(
    r"^(https?://)?(([\w-]+\.)+[a-z]{2,}|localhost|\d{1,3}(\.\d{1,3}){3})(:\d+)?([/?#]\S*)?$",
    re.IGNORECASE,
)
_YOUTUBE_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com")


def looks_like_url(text):
    return bool(_URL_RE.match((text or "").strip()))


def normalize_url(text):
    text = (text or "").strip()
    return text if re.match(r"^https?://", text, re.IGNORECASE) else "https://" + text


def is_youtube_url(text):
    if not looks_like_url(text):
        return False
    host = normalize_url(text).split("/")[2].split(":")[0].lower()
    return any(host == h or host.endswith("." + h) for h in _YOUTUBE_HOSTS)


def format_duration(seconds):
    if not seconds:
        return ""
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def fetch_info(url, cookies=None):
    """Look up title/duration/uploader without downloading anything."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "socket_timeout": 15,
    }
    if cookies:
        opts["cookiefile"] = cookies
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False) or {}
    return {
        "title": info.get("title") or "",
        "duration": info.get("duration"),
        "uploader": info.get("uploader") or info.get("channel") or "",
    }


def download(
    url,
    format_choice,
    output_dir,
    cookies=None,
    on_progress=None,
    on_status=None,
    cancel_event=None,
    quality=None,
):
    """Download `url` and return its title.

    Callbacks run in the calling thread; the caller must hand their data to
    the UI safely. `on_progress(percent, speed, eta)` fires while downloading,
    `on_status(key)` when merging/converting starts, with a key for i18n.t(). Setting `cancel_event`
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
            on_status("processing")

    opts = build_options(
        format_choice, output_dir, cookies, hook, pp_hook, ffmpeg_dir=find_ffmpeg(),
        quality=quality,
    )
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception:
        # yt-dlp may wrap our exception; the event is the source of truth.
        if cancel_event is not None and cancel_event.is_set():
            raise Cancelled() from None
        raise
    return (info or {}).get("title", "video")
