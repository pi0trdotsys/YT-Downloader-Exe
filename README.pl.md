<div align="center">

<img src="yt_2.jpeg" width="96" alt="">

# YT Downloader

**Aplikacja na Windows, macOS i Linux, która zapisuje filmy z YouTube jako MP4 albo sam dźwięk jako MP3.**

[🇬🇧 English](README.md) · 🇵🇱 Polski

[![CI](https://github.com/pi0trdotsys/YT-Downloader-Exe/actions/workflows/ci.yml/badge.svg)](https://github.com/pi0trdotsys/YT-Downloader-Exe/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/pi0trdotsys/YT-Downloader-Exe)](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest)
![Windows, macOS, Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-3776AB)
[![License](https://img.shields.io/github/license/pi0trdotsys/YT-Downloader-Exe)](LICENSE)

[**Pobierz**](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest) · [Zgłoś problem](https://github.com/pi0trdotsys/YT-Downloader-Exe/issues)

</div>

Wklejasz link, wybierasz format i jakość, a plik trafia do folderu Pobrane. To jeden program: nie potrzebujesz Pythona, wtyczki do przeglądarki ani konta. Jest też wersja konsolowa do terminala. Aplikacja służy [tylko do użytku osobistego](#licencja).

## Zrzuty ekranu

| Wklej link | Pobieranie | Gotowe |
|:---:|:---:|:---:|
| <img src="img/pl/gui-ready.png" width="280" alt="Okno z wklejonym linkiem, pod nim tytuł filmu, wybrane MP3 192 kbps i czerwony przycisk Pobierz"> | <img src="img/pl/gui-downloading.png" width="280" alt="Pobieranie w toku: 42%, prędkość, pozostały czas i przycisk Anuluj"> | <img src="img/pl/gui-done.png" width="280" alt="Pobieranie zakończone: 100%, nazwa zapisanego pliku i odnośnik Otwórz folder"> |

## Funkcje

- **Film jako MP4:** do wyboru jest najlepsza jakość, 1080p, 720p lub 480p. ffmpeg łączy obraz i dźwięk w prawdziwy plik `.mp4`.
- **Dźwięk jako MP3:** do wyboru jest 128, 192 lub 320 kbps.
- **Sprytne pole linku:** skopiowany link z YouTube wpisuje się sam, tytuł i długość widać przed pobraniem, a błędy już w trakcie pisania. Menu pod prawym przyciskiem ma opcje Wytnij, Kopiuj i Wklej.
- **Jeden link, jeden film:** z linku z `&list=` pobiera się jeden film, a nie cała playlista.
- **Czytelny postęp:** procent, prędkość i pozostały czas w oknie, a procent także w jego tytule. Enter zaczyna pobieranie, a Esc je przerywa.
- **Informacja o aktualizacji:** gdy wyjdzie nowa wersja aplikacji albo nowszy yt-dlp, mówi o tym wiersz na dole okna. Kliknięcie otwiera stronę z listą zmian i plikami do pobrania.
- **Pamięta Twoje wybory:** ostatni format, jakość dla każdego formatu i folder, a gdy plik jest gotowy, pokazuje skrót **Otwórz folder**.
- **Prawie bez przygotowań:** na Windowsie i Linuksie ffmpeg pobiera się sam przy pierwszym użyciu.
- **Filmy z ograniczeniami:** plik `cookies.txt` obok programu jest używany automatycznie, na przykład przy filmach z ograniczeniem wieku.
- **Po polsku i po angielsku:** aplikacja mówi w języku systemu, a mały przełącznik w oknie zmienia go od razu.
- **Ciemny motyw:** także na pasku tytułu w Windowsie, z ostrym obrazem na ekranach HiDPI.

## Jak zacząć

### Instalacja

Pobierz plik dla swojego systemu z [najnowszego wydania](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest):

| System | Aplikacja | Wersja konsolowa |
|---|---|---|
| Windows (x64) | `yt-downloader-GUI-windows-x64.exe` | `yt-windows-x64.exe` |
| Linux (x64) | `yt-downloader-GUI-linux-x64.tar.gz` | `yt-linux-x64.tar.gz` |
| macOS (Apple Silicon) | `yt-downloader-GUI-macos-arm64.zip` | `yt-macos-arm64.tar.gz` |
| macOS (Intel) | `yt-downloader-GUI-macos-x64.zip` | `yt-macos-x64.tar.gz` |

- **Windows:** kliknij plik exe dwa razy. SmartScreen może ostrzec, bo plik nie jest podpisany. Wybierz **Więcej informacji**, a potem **Uruchom mimo to**.
- **macOS:** rozpakuj plik i przenieś `YT Downloader.app` do Aplikacji. Aplikacja nie jest podpisana ani notaryzowana, więc za pierwszym razem kliknij ją prawym przyciskiem i wybierz **Otwórz** albo uruchom `xattr -dr com.apple.quarantine "YT Downloader.app"`.
- **Linux:** uruchom `tar -xzf yt-downloader-GUI-linux-x64.tar.gz && ./yt-downloader-GUI`. Potrzebne jest środowisko graficzne z X11 lub XWayland.

### Aktualizacja

Pobierz plik z [najnowszego wydania](https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest) i zastąp nim stary. Ustawienia zostają.

### Budowanie ze źródeł

Potrzebujesz Pythona 3.11 lub nowszego, bo wymagają go aktualne wersje yt-dlp.

```bash
git clone https://github.com/pi0trdotsys/YT-Downloader-Exe.git
cd YT-Downloader-Exe
pip install -r requirements.txt
python yt-downloader-GUI.py
```

Okno korzysta z Tkintera, który jest częścią Pythona. Na Linuksie czasem trzeba go doinstalować: `sudo apt install python3-tk`.

Pliki wykonywalne zbudujesz tak:

```bash
pip install pyinstaller
pyinstaller --noconfirm yt-downloader-GUI.spec
pyinstaller --noconfirm --onefile --name yt --paths . YT-downloader/yt.py
```

## Obsługa

1. Otwórz aplikację i wklej link do filmu albo kliknij **Wklej**. Skopiowany link z YouTube wpisze się sam.
2. Wybierz MP4 lub MP3 oraz jakość.
3. Jeśli chcesz, kliknij folder pod napisem **Zapisz w** i wskaż inny. Domyślnie jest to folder Pobrane.
4. Kliknij **Pobierz** albo naciśnij Enter. **Anuluj** lub Esc przerywa pobieranie.

### Wersja konsolowa

```bash
python YT-downloader/yt.py "https://www.youtube.com/watch?v=XXXXXXXXXXX" -f mp3 -o muzyka
```

`-f` to format (`mp3` lub `mp4`), a `-o` to folder (domyślnie bieżący). Bez linku lub formatu program o nie zapyta. Opcja `--lang pl` lub `--lang en` ustawia język komunikatów; domyślnie jest taki, jak wybrany w oknie. Jakość jest tu stała: 192 kbps dla MP3 i najlepsza dostępna dla MP4. Pobrane pliki `yt-…` przyjmują te same opcje.

### ffmpeg

Zamiana na MP3 oraz łączenie obrazu z dźwiękiem w MP4 wymagają programu [ffmpeg](https://ffmpeg.org/).

- **Windows i Linux:** jeśli brakuje ffmpeg, aplikacja pobierze go raz, przed pierwszym filmem. To ok. 200 MB z [oficjalnych FFmpeg-Builds projektu yt-dlp](https://github.com/yt-dlp/FFmpeg-Builds), sprawdzone sumą SHA-256 i zapisane w folderze użytkownika (`%LOCALAPPDATA%\YT-Downloader\ffmpeg` w Windowsie, `~/.local/share/YT-Downloader/ffmpeg` w Linuksie).
- **macOS:** zainstaluj go przez [Homebrew](https://brew.sh/): `brew install ffmpeg`. Aplikacja szuka go też w `/opt/homebrew/bin` i `/usr/local/bin`.
- **Już zainstalowany:** jeśli ffmpeg jest w `PATH`, aplikacja go użyje i niczego nie pobierze.

## Prywatność

- Aplikacja łączy się z YouTube, żeby odczytać dane filmu i go pobrać, oraz z GitHubem po ffmpeg (raz, tylko na Windowsie i Linuksie).
- Przy każdym otwarciu okna aplikacja pyta GitHuba o numer swojej najnowszej wersji, a rejestr pakietów Pythona (PyPI) o najnowszą wersję yt-dlp. Wersja konsolowa tego nie robi.
- Gdy pole linku jest puste, a Ty przechodzisz do okna, aplikacja sprawdza, czy w schowku jest link z YouTube. Resztę zawartości schowka ignoruje.
- Ustawienia zostają na Twoim komputerze, w pliku `YT-Downloader/settings.json` w folderze użytkownika.
- Plik `cookies.txt` może zawierać Twoją sesję logowania, więc nikomu go nie udostępniaj.

## Technologie

- Python 3 z [yt-dlp](https://github.com/yt-dlp/yt-dlp) i ffmpeg
- Tkinter jako okno, z własnym ciemnym motywem rysowanym na płótnach (canvas)
- PyInstaller, który tworzy `.exe` dla Windowsa, `.app` dla macOS i plik wykonywalny dla Linuksa
- Ruff i GitHub Actions do sprawdzania kodu, testów i budowania wydań

## Dla deweloperów

```bash
python -m unittest discover -s tests
pip install ruff && ruff check .
```

Testy okna wymagają ekranu i bez niego są pomijane. GitHub Actions uruchamia wszystko na Windowsie, macOS i Linuksie, a po wypchnięciu tagu `v*` buduje wydanie.

| Plik | Co robi |
|---|---|
| `yt-downloader-GUI.py` | okno |
| `YT-downloader/yt.py` | wersja konsolowa |
| `downloader.py` | pobieranie i ffmpeg, wspólne dla obu |
| `settings.py` | zapisane ustawienia |
| `i18n.py` | wszystkie teksty po polsku i angielsku |

Uwagi i poprawki są mile widziane: otwórz zgłoszenie albo pull request.

## Status projektu

Stabilny, zmiany są rzadkie. Znane ograniczenia:

- Pliki nie są podpisane, więc Windows i macOS pokazują ostrzeżenie przy pierwszym uruchomieniu.
- yt-dlp jest wbudowany w pliki wykonywalne. Gdy YouTube coś zmieni i pobieranie przestanie działać, potrzebne jest nowsze wydanie. Okno informuje, że wyszedł nowszy yt-dlp, a kliknięcie tego wiersza otwiera stronę z wydaniami.
- Komunikaty o błędach, które pochodzą z samego yt-dlp, są tylko po angielsku.

## Licencja

MIT, zobacz [LICENSE](LICENSE).

**Ważna uwaga:** ta aplikacja jest przeznaczona wyłącznie do użytku osobistego. Autorzy nie odpowiadają za jej niewłaściwe użycie. Pobieraj treści odpowiedzialnie i przestrzegaj regulaminu YouTube.

Podziękowania dla twórców bibliotek i narzędzi, dzięki którym ten projekt powstał.
