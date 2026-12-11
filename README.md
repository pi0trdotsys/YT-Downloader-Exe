# YT Downloader Exe

**Desktop app for Windows, macOS and Linux to download YouTube content as MP4 or MP3 · Aplikacja na Windows, macOS i Linux do pobierania treści z YouTube jako MP4 lub MP3**

[![License](https://img.shields.io/github/license/pi0trdotsys/YT-Downloader-Exe)](LICENSE)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)

**YT-Downloader-Exe** is a standalone application that allows you to download content from YouTube in MP4 or MP3 format. No Python installation is needed.

<div align="center">
    <img src="img/gui-ready.png" alt="Ready to download" width="290"/>
    <img src="img/gui-downloading.png" alt="Download in progress" width="290"/>
    <img src="img/gui-done.png" alt="Download finished" width="290"/>
</div>

## Features

- **Download Videos:** MP4 with a quality cap (Best, 1080p, 720p, 480p), merged with ffmpeg into a real `.mp4`.
- **Extract Audio:** MP3 at 128, 192 or 320 kbps.
- **Smart link field:** a copied YouTube link is picked up automatically, the video title and length are previewed, and mistakes are flagged while you type. A right-click menu offers Cut, Copy and Paste.
- **Modern interface:** dark theme (also on the Windows title bar), live progress with speed and ETA, the percentage in the window title, and HiDPI-sharp rendering.
- **Stays out of the way:** Enter starts, Esc cancels, the Download button turns into Cancel, and links with `&list=` download a single video, not a whole playlist.
- **Remembers you:** last format, quality per format and save folder (with an "Open folder" shortcut when done).
- **Little setup:** ffmpeg is fetched automatically on first use (Windows, Linux); `cookies.txt` is picked up if present.
- **Console version:** `YT-downloader/yt.py` shares the same download engine.

## Tech stack

- Python 3 with [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- Tkinter GUI (`yt-downloader-GUI.py`, custom dark theme drawn on canvases, HiDPI-aware); download logic lives in `downloader.py`
- PyInstaller (one spec file) to build the Windows `.exe`, the macOS `.app` and the Linux binary
- A console version is in `YT-downloader/yt.py` (`python YT-downloader/yt.py URL -f mp3 -o DIR`), sharing `downloader.py` with the GUI
- Ruff for linting, GitHub Actions for CI and for building release executables

## Getting started

### Download

Get the build for your system from the [Releases page](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases). Builds are produced by GitHub Actions whenever a `v*` tag is pushed.

| System | GUI | Console |
|--------|-----|---------|
| Windows (x64) | `yt-downloader-GUI-windows-x64.exe` | `yt-windows-x64.exe` |
| Linux (x64) | `yt-downloader-GUI-linux-x64.tar.gz` | `yt-linux-x64.tar.gz` |
| macOS (Apple Silicon) | `yt-downloader-GUI-macos-arm64.zip` | `yt-macos-arm64.tar.gz` |
| macOS (Intel) | `yt-downloader-GUI-macos-x64.zip` | `yt-macos-x64.tar.gz` |

- **Windows:** double-click the exe. SmartScreen may warn because the file is not code-signed; choose "More info" and "Run anyway".
- **macOS:** unzip and move `YT Downloader.app` to Applications. The app is not signed or notarized, so the first time use right-click, "Open" (or run `xattr -dr com.apple.quarantine "YT Downloader.app"`).
- **Linux:** `tar -xzf yt-downloader-GUI-linux-x64.tar.gz && ./yt-downloader-GUI`. A desktop environment with X11 or XWayland is required.

### Using the app

1. Open the application.
2. Paste the YouTube video URL (or click "Paste"; a copied link is filled in for you).
3. Select the format (MP4 or MP3) and quality.
4. Click "Download" (or press Enter) to start. Use "Cancel" (or Esc) to stop.
5. Optionally pick the target folder with the "Save to" button (default: your Downloads folder).
6. If a `cookies.txt` file is placed next to the program, it is used automatically (e.g. for age-restricted videos).

### ffmpeg

MP3 conversion and merging MP4 video with audio need [ffmpeg](https://ffmpeg.org/).

- **Windows and Linux:** if ffmpeg is not found, the app downloads it once on the first download (about 200 MB, from [yt-dlp's official FFmpeg-Builds](https://github.com/yt-dlp/FFmpeg-Builds), verified with SHA-256) into your user data folder (`%LOCALAPPDATA%\YT-Downloader\ffmpeg` on Windows, `~/.local/share/YT-Downloader/ffmpeg` on Linux).
- **macOS:** install it with [Homebrew](https://brew.sh/): `brew install ffmpeg`. The app also looks in `/opt/homebrew/bin` and `/usr/local/bin`.
- If ffmpeg is already installed and on your `PATH`, it is used and nothing is downloaded.

### Build / run from source

To build and run the project from source or make any modifications, you'll need:

1. **Python 3.x** - download it from [Python's official website](https://www.python.org/).
2. **Required libraries** - install them using pip:
   ```bash
   pip install -r requirements.txt
   ```

The GUI uses Tkinter (bundled with Python). See the ffmpeg section above for how it is provided on each system.

Run the app with `python yt-downloader-GUI.py` and the tests with `python -m unittest discover -s tests` (GUI tests need a display and are skipped otherwise). On Linux, Tkinter may need to be installed separately (`sudo apt install python3-tk`).

## Contributing

Contributions are welcome! If you have suggestions or improvements, feel free to create a pull request or open an issue.

## Acknowledgments

- Special thanks to the libraries and tools that made this project possible.

## Important Note

This application is intended for personal use only. The developers do not take responsibility for any misuse of the application. Please download content responsibly and adhere to YouTube's terms of service.

## Project status

Stable / low activity

## License

MIT - see [LICENSE](LICENSE).
