<div align="center">

<img src="yt_2.jpeg" width="96" alt="">

# YT Downloader

**Desktop app for Windows, macOS and Linux that saves YouTube videos as MP4 or just the sound as MP3.**

🇬🇧 English · [🇵🇱 Polski](README.pl.md)

[![CI](https://github.com/pi0trdotsys/YT-Downloader-Exe/actions/workflows/ci.yml/badge.svg)](https://github.com/pi0trdotsys/YT-Downloader-Exe/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/pi0trdotsys/YT-Downloader-Exe)](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest)
![Windows, macOS, Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-3776AB)
[![License](https://img.shields.io/github/license/pi0trdotsys/YT-Downloader-Exe)](LICENSE)

[**Download**](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest) · [Report a problem](https://github.com/pi0trdotsys/YT-Downloader-Exe/issues)

</div>

Paste a link, choose the format and quality, and the file lands in your Downloads folder. The app is a single program: you do not need Python, a browser extension or an account. There is also a console version for the terminal. It is meant for [personal use only](#license).

## Screenshots

| Paste a link | Downloading | Done |
|:---:|:---:|:---:|
| <img src="img/en/gui-ready.png" width="280" alt="Window with a pasted link, the video title below it, MP3 selected at 192 kbps and a red Download button"> | <img src="img/en/gui-downloading.png" width="280" alt="Download in progress: 42%, speed, time left and a Cancel button"> | <img src="img/en/gui-done.png" width="280" alt="Finished download: 100%, the name of the saved file and an Open folder link"> |

## Features

- **Video as MP4:** choose Best, 1080p, 720p or 480p. ffmpeg joins picture and sound into a real `.mp4` file.
- **Sound as MP3:** choose 128, 192 or 320 kbps.
- **Smart link field:** a copied YouTube link is filled in for you, the title and length appear before the download, and mistakes are flagged while you type. The right-click menu has Cut, Copy and Paste.
- **One link, one video:** links with `&list=` download a single video, not the whole playlist.
- **Clear progress:** percentage, speed and time left in the window, and the percentage also in its title. Enter starts the download and Esc cancels it.
- **Update notice:** when a new version of the app or a newer yt-dlp is out, a line at the bottom of the window tells you. A click opens the page with the list of changes and the download.
- **Remembers your choices:** the last format, the quality for each format and the folder, with an **Open folder** shortcut when the file is ready.
- **Little setup:** on Windows and Linux ffmpeg is downloaded by itself on first use.
- **Restricted videos:** a `cookies.txt` file next to the program is used automatically, for example for age-restricted videos.
- **Polish and English:** the app follows your system language, and a small switch in the window changes it at once.
- **Dark theme:** also on the Windows title bar, and sharp on HiDPI screens.

## Getting started

### Install

Get the file for your system from the [latest release](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest):

| System | App | Console version |
|---|---|---|
| Windows (x64) | `yt-downloader-GUI-windows-x64.exe` | `yt-windows-x64.exe` |
| Linux (x64) | `yt-downloader-GUI-linux-x64.tar.gz` | `yt-linux-x64.tar.gz` |
| macOS (Apple Silicon) | `yt-downloader-GUI-macos-arm64.zip` | `yt-macos-arm64.tar.gz` |
| macOS (Intel) | `yt-downloader-GUI-macos-x64.zip` | `yt-macos-x64.tar.gz` |

- **Windows:** double-click the exe. SmartScreen may warn you because the file is not code-signed. Choose **More info** and **Run anyway**.
- **macOS:** unzip the file and move `YT Downloader.app` to Applications. The app is not signed or notarized, so the first time right-click it and choose **Open**, or run `xattr -dr com.apple.quarantine "YT Downloader.app"`.
- **Linux:** run `tar -xzf yt-downloader-GUI-linux-x64.tar.gz && ./yt-downloader-GUI`. You need a desktop with X11 or XWayland.

### Update

Download the file from the [latest release](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest) and replace the old one. Your settings are kept.

### Build from source

You need Python 3.11 or newer, because current versions of yt-dlp require it.

```bash
git clone https://github.com/pi0trdotsys/YT-Downloader-Exe.git
cd YT-Downloader-Exe
pip install -r requirements.txt
python yt-downloader-GUI.py
```

The window uses Tkinter, which comes with Python. On Linux you may need to install it separately: `sudo apt install python3-tk`.

To build the executables yourself:

```bash
pip install pyinstaller
pyinstaller --noconfirm yt-downloader-GUI.spec
pyinstaller --noconfirm --onefile --name yt --paths . YT-downloader/yt.py
```

## Usage

1. Open the app and paste the video link, or click **Paste**. A copied YouTube link is filled in for you.
2. Choose MP4 or MP3 and the quality.
3. If you like, click the folder under **Save to** and pick another one. The default is your Downloads folder.
4. Click **Download** or press Enter. **Cancel** or Esc stops the download.

### Console version

```bash
python YT-downloader/yt.py "https://www.youtube.com/watch?v=XXXXXXXXXXX" -f mp3 -o music
```

`-f` is the format (`mp3` or `mp4`) and `-o` is the folder (the current one by default). Without a link or format the program asks for them. `--lang pl` or `--lang en` sets the language of the messages; by default it is the one chosen in the window. The quality is fixed here: 192 kbps for MP3 and the best available for MP4. The downloaded `yt-…` files take the same options.

### ffmpeg

MP3 conversion and joining MP4 video with sound need [ffmpeg](https://ffmpeg.org/).

- **Windows and Linux:** if ffmpeg is missing, the app downloads it once, before the first download. It is about 200 MB from [yt-dlp's official FFmpeg-Builds](https://github.com/yt-dlp/FFmpeg-Builds), checked with SHA-256 and kept in your user folder (`%LOCALAPPDATA%\YT-Downloader\ffmpeg` on Windows, `~/.local/share/YT-Downloader/ffmpeg` on Linux).
- **macOS:** install it with [Homebrew](https://brew.sh/): `brew install ffmpeg`. The app also looks in `/opt/homebrew/bin` and `/usr/local/bin`.
- **Already installed:** if ffmpeg is on your `PATH`, the app uses it and downloads nothing.

## Privacy

- The app connects to YouTube to look up and download the video, and to GitHub to fetch ffmpeg (once, on Windows and Linux only).
- Each time the window opens, the app asks GitHub for the number of its latest version and the Python package index (PyPI) for the latest yt-dlp version. The console version does not do this.
- When the link field is empty and you switch to the window, the app checks the clipboard for a YouTube link. It ignores everything else.
- The settings stay on your computer, in a `YT-Downloader/settings.json` file in your user folder.
- `cookies.txt` can contain your login session, so do not share it with anyone.

## Tech stack

- Python 3 with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and ffmpeg
- Tkinter for the window, with a custom dark theme drawn on canvases
- PyInstaller for the Windows `.exe`, the macOS `.app` and the Linux binary
- Ruff and GitHub Actions for checks, tests and building the releases

## Development

```bash
python -m unittest discover -s tests
pip install ruff && ruff check .
```

The window tests need a display and are skipped without one. GitHub Actions runs everything on Windows, macOS and Linux, and builds a release whenever a `v*` tag is pushed.

| File | What it does |
|---|---|
| `yt-downloader-GUI.py` | window |
| `YT-downloader/yt.py` | console version |
| `downloader.py` | downloading and ffmpeg, shared by both |
| `settings.py` | saved settings |
| `i18n.py` | every text in English and Polish |

Suggestions and improvements are welcome: open an issue or a pull request.

## Project status

Stable, with low activity. Known limitations:

- The builds are not signed, so Windows and macOS show a warning on the first start.
- yt-dlp is built into the executables. When YouTube changes something and downloads stop working, you need a newer release. The window tells you when a newer yt-dlp is out, and a click on that line opens the releases page.
- Error messages that come from yt-dlp itself are in English only.

## License

MIT, see [LICENSE](LICENSE).

**Important note:** this application is intended for personal use only. The developers do not take responsibility for any misuse of the application. Please download content responsibly and adhere to YouTube's terms of service.

Special thanks to the libraries and tools that made this project possible.
