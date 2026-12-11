"""Console version of the downloader (shares its logic with the GUI)."""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import downloader  # noqa: E402


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Download YouTube video as mp3/mp4.")
    parser.add_argument("url", nargs="?", help="video URL (asked interactively if omitted)")
    parser.add_argument("-f", "--format", choices=downloader.FORMATS, help="output format")
    parser.add_argument("-o", "--output", default=os.getcwd(), help="output directory")
    return parser.parse_args(argv)


def show_progress(percent, speed, eta):
    eta_text = f"{eta}s" if eta is not None else "N/A"
    print(
        f"\rDownloading: {percent:5.1f}% | {downloader.format_speed(speed)} | ETA: {eta_text}   ",
        end="",
        flush=True,
    )


def main(argv=None):
    args = parse_args(argv)
    url = args.url or input("Enter video URL: ").strip()
    fmt = args.format or input("Choose format (mp3/mp4): ").strip().lower()
    if not url:
        print("URL cannot be empty.")
        return 2
    if fmt not in downloader.FORMATS:
        print(f"Invalid format. Choose one of: {', '.join(downloader.FORMATS)}.")
        return 2

    try:
        if downloader.find_ffmpeg() is None:
            print("ffmpeg not found. Downloading it (one-time setup)...")
            downloader.install_ffmpeg(on_progress=show_progress)
            print()
        title = downloader.download(
            url, fmt, args.output, downloader.find_cookies(),
            on_progress=show_progress,
            on_status=lambda text: print(f"\n{text}"),
        )
    except KeyboardInterrupt:
        print("\nCancelled.")
        return 130
    except Exception as e:
        print(f"\nDownload error: {e}")
        return 1
    print(f"\nDownloaded: {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
