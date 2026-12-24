"""Console version of the downloader (shares its logic with the GUI)."""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import downloader  # noqa: E402
import settings  # noqa: E402
from i18n import LANGUAGES, decimal, set_language, t  # noqa: E402


def parse_args(argv=None):
    # The language comes first, because the help is translated too.
    lang = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    lang.add_argument("--lang")
    set_language(lang.parse_known_args(argv)[0].lang or settings.load()["language"])

    parser = argparse.ArgumentParser(description=t("cli_description"), add_help=False)
    arguments = parser.add_argument_group(t("cli_arguments"))
    arguments.add_argument("url", nargs="?", help=t("cli_help_url"))
    options = parser.add_argument_group(t("cli_options"))
    options.add_argument("-h", "--help", action="help", help=t("cli_help_help"))
    options.add_argument("-f", "--format", choices=downloader.FORMATS, help=t("cli_help_format"))
    options.add_argument("-o", "--output", default=os.getcwd(), help=t("cli_help_output"))
    options.add_argument("--lang", choices=LANGUAGES, help=t("cli_help_lang"))
    return parser.parse_args(argv)


def show_progress(percent, speed, eta):
    line = t("cli_progress", percent=decimal(percent, 1).rjust(5),
             speed=downloader.format_speed(speed), time_left=downloader.format_time_left(eta))
    print(f"\r{line}   ", end="", flush=True)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):  # a redirected Windows console may lack some letters
        sys.stdout.reconfigure(errors="replace")
    args = parse_args(argv)
    url = args.url or input(t("cli_ask_url")).strip()
    fmt = args.format or input(t("cli_ask_format")).strip().lower()
    if not url:
        print(t("cli_no_url"))
        return 2
    if fmt not in downloader.FORMATS:
        print(t("cli_bad_format", formats=", ".join(downloader.FORMATS)))
        return 2

    try:
        if downloader.find_ffmpeg() is None:
            print(t("cli_ffmpeg"))
            downloader.install_ffmpeg(on_progress=show_progress)
            print()
        title = downloader.download(
            url, fmt, args.output, downloader.find_cookies(),
            on_progress=show_progress,
            on_status=lambda key: print(f"\n{t(key)}"),
        )
    except KeyboardInterrupt:
        print(f"\n{t('cancelled')}")
        return 130
    except Exception as e:
        print(f"\n{t('cli_error', error=e)}")
        return 1
    print(f"\n{t('cli_done', title=title)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
