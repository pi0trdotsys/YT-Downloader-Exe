import ctypes
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog

import downloader

# --- Palette -----------------------------------------------------------------
BG = "#0f1115"
CARD = "#171a21"
FIELD = "#1e222b"
BORDER = "#2a2f3b"
TEXT = "#e9ecf3"
MUTED = "#8b93a7"
ACCENT = "#ff3b4e"
ACCENT_HOVER = "#ff5a69"
OK = "#3ddc97"
ERROR = "#ff6b6b"

if sys.platform == "win32":
    FONT = "Segoe UI"
elif sys.platform == "darwin":
    FONT = "Helvetica Neue"
else:
    FONT = "DejaVu Sans"
POLL_MS = 100
FOOTER = "For personal use only  \u2022  " + (
    "ffmpeg is required (brew install ffmpeg)"
    if sys.platform == "darwin"
    else "ffmpeg is downloaded once on first use"
)
WIDTH = 620
PAD = 28
INNER = WIDTH - 2 * PAD

SCALE = 1.0  # pixels per 96-dpi pixel; set by init_scale() once Tk exists


def px(n):
    return int(round(n * SCALE))


def enable_hidpi():
    """Opt out of Windows bitmap scaling so the window is rendered sharp."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def init_scale(root):
    global SCALE
    SCALE = max(1.0, root.winfo_fpixels("1i") / 96)


def rounded_points(x1, y1, x2, y2, r):
    """Polygon points for a rounded rectangle (use with smooth=True)."""
    return [
        x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
        x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
        x1, y1 + r, x1, y1,
    ]


class RoundedButton(tk.Canvas):
    def __init__(self, master, text, command, width, height, *, bg=ACCENT, fg="#ffffff",
                 hover=ACCENT_HOVER, outline=None, parent_bg=BG, radius=12, font=None):
        width, height, radius = px(width), px(height), px(radius)
        super().__init__(master, width=width, height=height, bg=parent_bg,
                         highlightthickness=0, bd=0)
        self.command = command
        self.w, self.h = width, height
        self.enabled = True
        self.colors = {}
        self.shape = self.create_polygon(
            rounded_points(1, 1, width - 1, height - 1, radius), smooth=True, width=1
        )
        self.label = self.create_text(width / 2, height / 2, text=text, font=font)
        self.style(bg=bg, fg=fg, hover=hover, outline=outline)
        self.bind("<Enter>", lambda _e: self._paint(True))
        self.bind("<Leave>", lambda _e: self._paint(False))
        self.bind("<ButtonRelease-1>", self._release)

    def style(self, *, bg, fg, hover, outline=None, text=None):
        self.colors = {"bg": bg, "fg": fg, "hover": hover, "outline": outline or bg}
        if text is not None:
            self.itemconfig(self.label, text=text)
        self._paint(False)

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.config(cursor="hand2" if enabled else "arrow")
        self._paint(False)

    def _paint(self, hovering):
        c = self.colors
        if not self.enabled:
            fill, fg, outline = FIELD, MUTED, BORDER
        else:
            fill = c["hover"] if hovering else c["bg"]
            fg, outline = c["fg"], c["outline"]
        self.itemconfig(self.shape, fill=fill, outline=outline)
        self.itemconfig(self.label, fill=fg)

    def _release(self, event):
        inside = 0 <= event.x <= self.w and 0 <= event.y <= self.h
        if self.enabled and inside and self.command:
            self.command()


class Segmented(tk.Canvas):
    """Two-option toggle bound to a StringVar."""

    def __init__(self, master, variable, values, width=180, height=40, parent_bg=BG):
        super().__init__(master, width=width, height=height, bg=parent_bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        width, height = px(width), px(height)
        self.config(width=width, height=height)
        self.var, self.values, self.w, self.h = variable, values, width, height
        self.enabled = True
        self.bind("<Button-1>", self._click)
        self.var.trace_add("write", lambda *_: self.draw())
        self.draw()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.config(cursor="hand2" if enabled else "arrow")
        self.draw()

    def draw(self):
        self.delete("all")
        self.create_polygon(rounded_points(1, 1, self.w - 1, self.h - 1, px(12)),
                            smooth=True, fill=FIELD, outline=BORDER)
        half = self.w / 2
        for i, value in enumerate(self.values):
            selected = self.var.get() == value
            if selected:
                color = ACCENT if self.enabled else BORDER
                self.create_polygon(
                    rounded_points(i * half + px(4), px(4), (i + 1) * half - px(4),
                                   self.h - px(4), px(9)),
                    smooth=True, fill=color, outline=color,
                )
            self.create_text(
                i * half + half / 2, self.h / 2, text=value.upper(),
                fill="#ffffff" if selected else MUTED, font=(FONT, 10, "bold"),
            )

    def _click(self, event):
        if self.enabled:
            self.var.set(self.values[0 if event.x < self.w / 2 else 1])


class ProgressBar(tk.Canvas):
    def __init__(self, master, width, height=10, parent_bg=CARD):
        width, height = px(width), px(height)
        super().__init__(master, width=width, height=height, bg=parent_bg,
                         highlightthickness=0, bd=0)
        self.w, self.h = width, height
        self.value = 0.0
        self._spin = None
        self._pos = 0
        self.draw()

    def _pill(self, x1, x2, color):
        if x2 - x1 < self.h:
            x2 = x1 + self.h
        self.create_polygon(rounded_points(x1, 0, x2, self.h, self.h / 2),
                            smooth=True, fill=color, outline=color)

    def draw(self):
        self.delete("all")
        self._pill(0, self.w, FIELD)
        if self.value > 0:
            self._pill(0, self.w * self.value / 100, ACCENT)

    def set(self, value):
        self.stop_indeterminate()
        self.value = max(0.0, min(100.0, value))
        self.draw()

    def start_indeterminate(self):
        if self._spin is None:
            self._tick()

    def stop_indeterminate(self):
        if self._spin is not None:
            self.after_cancel(self._spin)
            self._spin = None

    def _tick(self):
        block = self.w * 0.3
        self.delete("all")
        self._pill(0, self.w, FIELD)
        x1 = max(0, self._pos - block)
        x2 = min(self.w, self._pos)
        if x2 - x1 > 2:
            self._pill(x1, max(x2, x1 + self.h), ACCENT)
        self._pos = (self._pos + px(10)) % (self.w + block)
        self._spin = self.after(25, self._tick)


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.worker = None
        self.cancel_event = threading.Event()
        self.output_dir = downloader.default_output_dir()
        self.busy = False
        self.cancelling = False
        self.phase = "Downloading..."

        root.title("YT Downloader")
        root.configure(bg=BG)
        root.resizable(False, False)
        if sys.platform == "win32":
            try:
                root.iconbitmap(downloader.resource_path("yt_2.ico"))
            except tk.TclError:
                pass

        self._build_header()
        self._build_form()
        self.main_button = RoundedButton(
            root, "Download", self.on_main_button, INNER, 52,
            radius=14, font=(FONT, 13, "bold"),
        )
        self.main_button.pack(padx=px(PAD), pady=(px(20), 0))
        self._build_progress()
        tk.Label(
            root, text=FOOTER,
            bg=BG, fg=MUTED, font=(FONT, 8),
        ).pack(pady=(px(14), px(12)))

        root.update_idletasks()
        height = root.winfo_reqheight()
        width = px(WIDTH)
        x = (root.winfo_screenwidth() - width) // 2
        y = max(0, (root.winfo_screenheight() - height) // 3)
        root.geometry(f"{width}x{height}+{x}+{y}")

        root.bind("<Return>", lambda _e: self.on_main_button() if not self.busy else None)
        root.after(POLL_MS, self.poll_events)

    # -- layout ---------------------------------------------------------------
    def _build_header(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=px(PAD), pady=(px(24), 0))
        logo = tk.Canvas(header, width=px(44), height=px(44), bg=BG, highlightthickness=0)
        logo.create_polygon(rounded_points(1, px(6), px(44) - 1, px(38), px(11)), smooth=True,
                            fill=ACCENT, outline=ACCENT)
        logo.create_polygon(
            [px(v) for v in (18, 15, 18, 29, 31, 22)], fill="#ffffff", outline="#ffffff"
        )
        logo.pack(side="left")
        titles = tk.Frame(header, bg=BG)
        titles.pack(side="left", padx=px(14))
        tk.Label(titles, text="YT Downloader", bg=BG, fg=TEXT,
                 font=(FONT, 20, "bold")).pack(anchor="w")
        tk.Label(titles, text="Save videos as MP4 or audio as MP3", bg=BG, fg=MUTED,
                 font=(FONT, 10)).pack(anchor="w")

    def _caption(self, parent, text):
        tk.Label(parent, text=text.upper(), bg=BG, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor="w", pady=(0, px(6)))

    def _build_form(self):
        form = tk.Frame(self.root, bg=BG)
        form.pack(fill="x", padx=px(PAD), pady=(px(22), 0))

        self._caption(form, "Video link")
        row = tk.Frame(form, bg=BG)
        row.pack(fill="x")
        self.url_entry = tk.Entry(
            row, bg=FIELD, fg=TEXT, insertbackground=TEXT, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
            font=(FONT, 11), selectbackground=ACCENT, selectforeground="#ffffff",
            disabledbackground=FIELD, disabledforeground=MUTED,
        )
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=px(10))
        self.paste_button = RoundedButton(
            row, "Paste", self.paste_url, 84, 42, bg=FIELD, hover=BORDER, outline=BORDER,
            fg=TEXT, radius=10, font=(FONT, 10, "bold"),
        )
        self.paste_button.pack(side="left", padx=(px(10), 0))

        options = tk.Frame(form, bg=BG)
        options.pack(fill="x", pady=(px(18), 0))
        left = tk.Frame(options, bg=BG)
        left.pack(side="left")
        self._caption(left, "Format")
        self.format_var = tk.StringVar(value="mp3")
        self.format_toggle = Segmented(left, self.format_var, downloader.FORMATS)
        self.format_toggle.pack()

        right = tk.Frame(options, bg=BG)
        right.pack(side="right")
        self._caption(right, "Save to")
        self.folder_button = RoundedButton(
            right, self._folder_text(), self.choose_folder, 340, 40, bg=FIELD,
            hover=BORDER, outline=BORDER, fg=TEXT, radius=12, font=(FONT, 9),
        )
        self.folder_button.pack()

    def _build_progress(self):
        card = tk.Frame(self.root, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="x", padx=px(PAD), pady=(px(20), 0))
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="x", padx=px(18), pady=px(16))

        top = tk.Frame(inner, bg=CARD)
        top.pack(fill="x")
        self.percent_label = tk.Label(top, text="0%", bg=CARD, fg=TEXT,
                                      font=(FONT, 24, "bold"))
        self.percent_label.pack(side="left")
        self.detail_label = tk.Label(top, text="", bg=CARD, fg=MUTED, font=(FONT, 10))
        self.detail_label.pack(side="right", pady=(px(10), 0))

        self.progress_bar = ProgressBar(inner, INNER - 39)
        self.progress_bar.pack(pady=(px(8), px(10)))

        bottom = tk.Frame(inner, bg=CARD)
        bottom.pack(fill="x")
        self.status_label = tk.Label(
            bottom, text="Ready. Paste a link to begin.", bg=CARD, fg=MUTED,
            font=(FONT, 10), anchor="w", justify="left", wraplength=px(INNER - 160),
        )
        self.status_label.pack(side="left", fill="x", expand=True)
        self.open_label = tk.Label(bottom, text="Open folder", bg=CARD, fg=ACCENT,
                                   font=(FONT, 10, "underline"), cursor="hand2")
        self.open_label.bind("<Button-1>", lambda _e: self.open_folder())

    # -- helpers --------------------------------------------------------------
    def _folder_text(self):
        path = self.output_dir
        return path if len(path) <= 46 else "..." + path[-43:]

    def _set_status(self, text, color=MUTED):
        self.status_label.config(text=text, fg=color)

    def paste_url(self):
        try:
            text = self.root.clipboard_get().strip()
        except tk.TclError:
            return
        self.url_entry.delete(0, tk.END)
        self.url_entry.insert(0, text)

    def choose_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.output_dir)
        if chosen:
            self.output_dir = os.path.normpath(chosen)
            self.folder_button.itemconfig(self.folder_button.label, text=self._folder_text())

    def open_folder(self):
        if sys.platform == "win32":
            os.startfile(self.output_dir)
        else:
            opener = "open" if sys.platform == "darwin" else "xdg-open"
            try:
                subprocess.Popen([opener, self.output_dir])
            except OSError:
                pass

    def _set_busy(self, busy):
        self.busy = busy
        for widget in (self.format_toggle, self.paste_button, self.folder_button):
            widget.set_enabled(not busy)
        self.url_entry.config(state="disabled" if busy else "normal")
        if busy:
            self.main_button.style(bg=FIELD, fg=TEXT, hover=BORDER, outline=BORDER,
                                   text="Cancel")
        else:
            self.main_button.style(bg=ACCENT, fg="#ffffff", hover=ACCENT_HOVER,
                                   text="Download")
            self.main_button.set_enabled(True)

    # -- actions --------------------------------------------------------------
    def on_main_button(self):
        if self.busy:
            self.cancel_download()
        else:
            self.start_download()

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            self._set_status("Paste a YouTube link first.", ERROR)
            self.url_entry.focus_set()
            return
        if self.worker and self.worker.is_alive():
            return

        self.cancel_event.clear()
        self.cancelling = False
        self.phase = "Downloading..."
        self.open_label.pack_forget()
        self.percent_label.config(text="0%")
        self.detail_label.config(text="")
        self.progress_bar.set(0)
        self._set_status("Starting...", MUTED)
        self._set_busy(True)
        self.worker = threading.Thread(
            target=self.run_download,
            args=(url, self.format_var.get(), self.output_dir),
            daemon=True,
        )
        self.worker.start()

    def cancel_download(self):
        self.cancelling = True
        self.cancel_event.set()
        self.main_button.set_enabled(False)
        self.main_button.itemconfig(self.main_button.label, text="Cancelling...")
        self._set_status("Cancelling...", MUTED)

    def run_download(self, url, fmt, output_dir):
        """Runs in the worker thread: only talks to the UI through the queue."""
        try:
            if downloader.find_ffmpeg() is None:
                self.events.put(("phase", "Setting up ffmpeg (one-time download)..."))
                downloader.install_ffmpeg(
                    on_progress=lambda *p: self.events.put(("progress", p)),
                    cancel_event=self.cancel_event,
                )
                self.events.put(("phase", "Downloading..."))
            title = downloader.download(
                url, fmt, output_dir, downloader.find_cookies(),
                on_progress=lambda *p: self.events.put(("progress", p)),
                on_status=lambda text: self.events.put(("status", text)),
                cancel_event=self.cancel_event,
            )
            self.events.put(("done", title))
        except downloader.Cancelled:
            self.events.put(("cancelled", None))
        except Exception as e:  # yt-dlp, ffmpeg or I/O errors alike
            self.events.put(("error", str(e)))

    def poll_events(self):
        """Runs in the Tk thread."""
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "progress":
                    if not self.cancelling:
                        self.show_progress(*payload)
                elif kind == "phase":
                    self.phase = payload
                    if not self.cancelling:
                        self.progress_bar.set(0)
                        self.percent_label.config(text="0%")
                        self._set_status(payload, MUTED)
                elif kind == "status":
                    if not self.cancelling:
                        self.percent_label.config(text="100%")
                        self.detail_label.config(text="")
                        self.progress_bar.start_indeterminate()
                        self._set_status(payload, MUTED)
                else:
                    self.finish(kind, payload)
        except queue.Empty:
            pass
        self.root.after(POLL_MS, self.poll_events)

    def show_progress(self, percent, speed, eta):
        eta_text = f"ETA {eta}s" if eta is not None else "ETA --"
        self.percent_label.config(text=f"{percent:.0f}%")
        self.detail_label.config(text=f"{downloader.format_speed(speed)}   •   {eta_text}")
        self.progress_bar.set(percent)
        self._set_status(self.phase, MUTED)

    def finish(self, kind, payload):
        self._set_busy(False)
        self.progress_bar.set(100 if kind == "done" else 0)
        self.detail_label.config(text="")
        self.percent_label.config(text="100%" if kind == "done" else "0%")
        if kind == "done":
            self.url_entry.delete(0, tk.END)
            title = payload if len(payload) <= 70 else payload[:67] + "..."
            self._set_status(f"Saved: {title}", OK)
            self.open_label.pack(side="right", padx=(px(10), 0))
        elif kind == "cancelled":
            self._set_status("Cancelled.", MUTED)
        else:
            message = payload.replace("ERROR: ", "")
            if len(message) > 220:
                message = message[:217] + "..."
            self._set_status(message, ERROR)


if __name__ == "__main__":
    enable_hidpi()
    root = tk.Tk()
    init_scale(root)
    App(root)
    root.mainloop()
