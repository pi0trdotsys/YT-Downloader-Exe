# YT Downloader Exe

**Windows exe to download YouTube content as MP4 or MP3 · Plik exe do pobierania treści z YouTube jako MP4 lub MP3**

[![License](https://img.shields.io/github/license/pi0trdotsys/YT-Downloader-Exe)](LICENSE)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)

**YT-Downloader-Exe** is a standalone executable that allows you to download any content from YouTube in MP4 or MP3 format.

<div align="center">
    <img src="img/screenshot22.png" alt="Application Screenshot 1" width="360" style="display: inline-block;"/>
    <img src="img/screenshot_222.png" alt="Application Screenshot 2" width="350" style="display: inline-block;"/>
</div>

## Features

- **Download Videos:** Save your favorite YouTube videos in high-quality MP4 format.
- **Extract Audio:** Download audio tracks in MP3 format for offline listening.
- **User-Friendly Interface:** Simple and intuitive GUI for a smooth user experience.

## Tech stack

- Python 3 with [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- Tkinter GUI (`yt-downloader-GUI.py`, custom dark theme drawn on canvases, HiDPI-aware); download logic lives in `downloader.py`
- PyInstaller (`.spec` files) to build the Windows executables
- A console version is in `YT-downloader/yt.py` (`python YT-downloader/yt.py URL -f mp3 -o DIR`), sharing `downloader.py` with the GUI
- Ruff for linting, GitHub Actions for CI and for building release executables

## Getting started

### Run the executable

No installation required. Download `yt-downloader-GUI.exe` (GUI) or `yt.exe` (console) from the [Releases page](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases). Executables are built by GitHub Actions when a `v*` tag is pushed. On the first download the app fetches [ffmpeg](https://ffmpeg.org/) once (about 200 MB, from [yt-dlp's official FFmpeg-Builds](https://github.com/yt-dlp/FFmpeg-Builds), verified with SHA-256) into `%LOCALAPPDATA%\YT-Downloader\ffmpeg`. If ffmpeg is already on your `PATH`, that copy is used instead.

1. Open the application.
2. Paste the YouTube video URL into the input field.
3. Select the desired format (MP4 or MP3).
4. Click the "Download" button to start the process. Use "Cancel" to stop it.
5. Optionally pick the target folder with the "Save to" button (default: your Downloads folder).
6. If a `cookies.txt` file is placed next to the executable, it is used automatically (e.g. for age-restricted videos).

### Build / run from source

To build and run the project from source or make any modifications, you'll need:

1. **Python 3.x** - download it from [Python's official website](https://www.python.org/).
2. **Required libraries** - install them using pip:
   ```bash
   pip install -r requirements.txt
   ```

The GUI uses Tkinter (bundled with Python). ffmpeg is needed for MP3 conversion and for merging MP4 video and audio. On Windows it is downloaded automatically on first use; on other systems install it with your package manager.

Run the app with `python yt-downloader-GUI.py` and the tests with `python -m unittest discover -s tests`.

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
