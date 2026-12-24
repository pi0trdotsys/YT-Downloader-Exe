import ctypes
import math
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog

import downloader
import settings
import version
from i18n import CHOICES, set_language, t

# --- Palette -----------------------------------------------------------------
BG = "#0f1115"
CARD = "#171a21"
FIELD = "#1e222b"
BORDER = "#2a2f3b"
TEXT = "#e9ecf3"
MUTED = "#8b93a7"
SUBTLE = "#c3c9d8"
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
RELEASES_URL = "https://github.com/pi0trdotsys/YT-Downloader-Exe/releases/latest"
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


def _colorref(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return r | (g << 8) | (b << 16)


def dark_title_bar(root):
    """Match the Windows title bar to the theme (Windows 10/11; no-op elsewhere)."""
    if sys.platform != "win32":
        return
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        dwm = ctypes.windll.dwmapi

        def set_attr(attribute, value):
            c_value = ctypes.c_int(value)
            return dwm.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(c_value), ctypes.sizeof(c_value)
            )

        for attribute in (20, 19):  # USE_IMMERSIVE_DARK_MODE (new / old id)
            if set_attr(attribute, 1) == 0:
                break
        # Windows 11: paint the caption, its text and the border in theme colors.
        set_attr(35, _colorref(BG))      # DWMWA_CAPTION_COLOR
        set_attr(36, _colorref(TEXT))    # DWMWA_TEXT_COLOR
        set_attr(34, _colorref(BORDER))  # DWMWA_BORDER_COLOR
    except (AttributeError, OSError):
        pass


def quality_choices(fmt):
    """Values and their labels, in the current language."""
    if fmt == "mp3":
        return downloader.MP3_QUALITIES, {"128": "128K", "192": "192K", "320": "320K"}
    return downloader.MP4_QUALITIES, {"best": t("best").upper(), "1080": "1080P",
                                      "720": "720P", "480": "480P"}


def rounded_points(x1, y1, x2, y2, r):
    """Polygon points for a rounded rectangle (use with smooth=True)."""
    return [
        x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
        x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
        x1, y1 + r, x1, y1,
    ]


# Left brace of the NullPointer Studio mark in its 240 x 180 box (use with smooth=True).
STUDIO_BRACE = (
    (54, 8), (32, 8), (32, 30), (32, 30), (32, 68), (32, 68), (32, 90), (10, 90), (10, 90),
    (32, 90), (32, 112), (32, 112), (32, 150), (32, 150), (32, 172), (54, 172),
)


def draw_studio_mark(canvas, x, y, height, color):
    """Draw the NullPointer Studio mark, an N in braces, and return its items."""
    k = height / 180
    lines = [
        canvas.create_line([(x + u * k, y + v * k) for u, v in points], smooth=smooth,
                           fill=color, width=max(1, 14 * k), capstyle="round", joinstyle="round")
        for points, smooth in (
            (STUDIO_BRACE, True),
            ([(240 - u, v) for u, v in STUDIO_BRACE], True),
            ([(68, 153), (68, 33), (172, 153), (172, 33)], False),
        )
    ]
    box = x + 162 * k, y + 153 * k, x + 182 * k, y + 173 * k
    return [*lines, canvas.create_oval(box, fill=color, outline="")]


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

    def style(self, *, bg, fg, hover, outline=None):
        self.colors = {"bg": bg, "fg": fg, "hover": hover, "outline": outline or bg}
        self._paint(False)

    def set_text(self, text):
        self.itemconfig(self.label, text=text)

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
    """Toggle with any number of options, bound to a StringVar."""

    def __init__(self, master, variable, values, width=180, height=40, labels=None,
                 parent_bg=BG, accent=ACCENT, font_size=10):
        super().__init__(master, width=width, height=height, bg=parent_bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        width, height = px(width), px(height)
        self.config(width=width, height=height)
        self.var, self.values, self.w, self.h = variable, list(values), width, height
        self.labels = labels or {}
        self.accent, self.font_size = accent, font_size
        self.enabled = True
        self.bind("<Button-1>", self._click)
        self.var.trace_add("write", lambda *_: self.draw())
        self.draw()

    def set_values(self, values, labels=None):
        self.values, self.labels = list(values), labels or {}
        self.draw()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.config(cursor="hand2" if enabled else "arrow")
        self.draw()

    def draw(self):
        self.delete("all")
        self.create_polygon(rounded_points(1, 1, self.w - 1, self.h - 1, px(12)),
                            smooth=True, fill=FIELD, outline=BORDER)
        cell = self.w / max(1, len(self.values))
        for i, value in enumerate(self.values):
            selected = self.var.get() == value
            if selected:
                color = self.accent if self.enabled else BORDER
                self.create_polygon(
                    rounded_points(i * cell + px(4), px(4), (i + 1) * cell - px(4),
                                   self.h - px(4), px(9)),
                    smooth=True, fill=color, outline=color,
                )
            self.create_text(
                i * cell + cell / 2, self.h / 2, text=self.labels.get(value, value.upper()),
                fill="#ffffff" if selected else MUTED,
                font=(FONT, self.font_size, "bold"),
            )

    def _click(self, event):
        if self.enabled and self.values:
            index = min(len(self.values) - 1, int(event.x / (self.w / len(self.values))))
            self.var.set(self.values[index])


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


def animations_enabled():
    """False when animations are turned off in the Windows settings."""
    enabled = ctypes.c_int(1)
    if sys.platform == "win32":
        try:  # SPI_GETCLIENTAREAANIMATION
            ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)
        except (AttributeError, OSError):
            pass
    return bool(enabled.value)


def _phase(ms, start, end):
    """Progress from 0 to 1 between two moments, with a soft start and stop."""
    t = min(1.0, max(0.0, (ms - start) / (end - start)))
    return t * t * (3 - 2 * t)


def _blend(a, b, t):
    """Color between a and b, because a canvas has no transparency."""
    parts = ((int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in parts)


class StartScreen(tk.Canvas):
    """Covers the window for 0.9 s: the play button turns into a download arrow and back, then
    flies to its place in the header. The app already works underneath, so nothing waits for
    it, and a click or a key closes it at once."""

    DURATION = 900  # ms

    def __init__(self, root, logo):
        super().__init__(root, bg=BG, highlightthickness=0, bd=0)
        self.logo = logo  # the header logo, where the animation ends
        self.started = None
        self.studio = []
        self.box = self.create_polygon(0, 0, 0, 0, smooth=True)
        self.arrow = self.create_polygon(0, 0, 0, 0)
        self.track = self.create_line(0, 0, 0, 0, capstyle="round")
        self.bar = self.create_line(0, 0, 0, 0, capstyle="round")
        self.place(x=0, y=0, relwidth=1, relheight=1)
        self.bind("<Button-1>", self.close)
        self.bind_all("<Key>", self.close)
        self._job = self.after(1, self._tick)

    def _tick(self):
        # Planned before drawing, so an error in draw() cannot leave the window covered.
        self._job = self.after(15, self._tick)
        if self.started is None:
            if not self.winfo_viewable():
                return
            self.started = time.perf_counter()
        ms = (time.perf_counter() - self.started) * 1000
        if ms < self.DURATION:
            self.draw(ms)
        else:
            self.close()

    def draw(self, ms):
        width, height = self.winfo_width(), self.winfo_height()
        fly = _phase(ms, 740, 900)
        # Pop in slightly too big; the flight ends at the size of the header logo.
        pop = 0.6 + 0.43 * _phase(ms, 0, 160) - 0.03 * _phase(ms, 140, 230)
        k = SCALE * pop * (3.4 - 2.4 * fly)
        x, y = width / 2, height * 0.42
        x += (self.logo.winfo_rootx() - self.winfo_rootx() + px(22) - x) * fly
        y += (self.logo.winfo_rooty() - self.winfo_rooty() + px(22) - y) * fly
        color = _blend(BG, ACCENT, _phase(ms, 0, 120))
        self.coords(self.box, *rounded_points(x - 21 * k, y - 16 * k, x + 21 * k, y + 16 * k,
                                              11 * k))
        self.itemconfig(self.box, fill=color, outline=color)

        # Play (0) turns into a download arrow (1), which hops while the bar below it fills.
        turn = _phase(ms, 210, 390) - _phase(ms, 740, 880)
        lift = 4 * turn + 3 * math.sin(math.pi * _phase(ms, 390, 640))
        cos, sin = math.cos(math.pi / 2 * turn), math.sin(math.pi / 2 * turn)
        points = []
        for u, v in ((-4.3, -7), (-4.3, 7), (8.7, 0)):  # turned around its middle
            points += [x + k * (0.3 + u * cos - v * sin), y + k * (u * sin + v * cos - lift)]
        self.coords(self.arrow, *points)
        self.itemconfig(self.arrow, fill=_blend(color, "#ffffff", _phase(ms, 40, 160)))
        glow = _phase(ms, 300, 400) - _phase(ms, 740, 800)
        filled = _phase(ms, 390, 640)
        for item, length, light in ((self.track, 1, 0.35), (self.bar, filled, 1)):
            self.coords(item, x - 8 * k, y + 9.5 * k, x + (16 * length - 8) * k, y + 9.5 * k)
            self.itemconfig(item, width=2.8 * k, fill=_blend(color, "#ffffff", light * glow),
                            state="normal" if length else "hidden")

        if not self.studio:
            self.studio = self._add_studio(width, height)
        shown = _phase(ms, 120, 380) - _phase(ms, 740, 880)
        for item in self.studio:
            self.itemconfig(item, fill=_blend(BG, TEXT, shown))

    def _add_studio(self, width, height):
        name = self.create_text(0, 0, text="NullPointer Studio", font=(FONT, 11), anchor="w")
        left, _top, right, _bottom = self.bbox(name)
        x, y = (width - (right - left) - px(41)) / 2, height - px(48)
        self.coords(name, x + px(41), y + px(12))
        return [*draw_studio_mark(self, x, y, px(24), BG), name]

    def close(self, _event=None):
        if self._job is not None:
            self.destroy()

    def destroy(self):
        if self._job is not None:  # also when the whole window closes during the animation
            self.after_cancel(self._job)
            self._job = None
            self.unbind_all("<Key>")
        super().destroy()


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.worker = None
        self.cancel_event = threading.Event()
        self.settings = settings.load()
        self.output_dir = self.settings["output_dir"] or downloader.default_output_dir()
        self.qualities = {
            "mp3": self.settings["quality_mp3"],
            "mp4": self.settings["quality_mp4"],
        }
        self.busy = False
        self.cancelling = False
        self.phase = "downloading"
        self.info_token = 0
        self.info_job = None
        self._switching = False
        self.texts = {}  # widget: function that gives its text in the current language
        set_language(self.settings["language"])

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
            root, "", self.on_main_button, INNER, 52,
            radius=14, font=(FONT, 13, "bold"),
        )
        self._show(self.main_button, lambda: t("download"))
        self.main_button.pack(padx=px(PAD), pady=(px(20), 0))
        self._build_progress()
        self._build_footer()
        self.update_label = tk.Label(  # shown only when there is something to say
            root, bg=BG, fg=SUBTLE, font=(FONT, 8), wraplength=px(INNER),
        )

        root.update_idletasks()
        height = root.winfo_reqheight()
        width = px(WIDTH)
        x = (root.winfo_screenwidth() - width) // 2
        y = max(0, (root.winfo_screenheight() - height) // 3)
        root.geometry(f"{width}x{height}+{x}+{y}")
        dark_title_bar(root)

        root.bind("<Return>", lambda _e: self.on_main_button() if not self.busy else None)
        root.bind("<Escape>", self._on_escape)
        root.bind("<FocusIn>", self._on_focus_in)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.url_entry.focus_set()
        root.after(300, self.maybe_prefill_from_clipboard)
        root.after(POLL_MS, self.poll_events)
        threading.Thread(target=self.check_yt_dlp, daemon=True).start()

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
        self.logo = logo
        titles = tk.Frame(header, bg=BG)
        titles.pack(side="left", padx=px(14))
        tk.Label(titles, text="YT Downloader", bg=BG, fg=TEXT,
                 font=(FONT, 20, "bold")).pack(anchor="w")
        tagline = tk.Label(titles, bg=BG, fg=MUTED, font=(FONT, 10))
        self._show(tagline, lambda: t("tagline"))
        tagline.pack(anchor="w")
        self.language_var = tk.StringVar(value=self.settings["language"])
        self.language_toggle = Segmented(header, self.language_var, CHOICES, width=156, height=28,
                                         accent=BORDER, font_size=8)
        self.language_toggle.pack(side="right", anchor="n", pady=(px(6), 0))
        self.language_var.trace_add("write", self._on_language_change)

    def _show(self, widget, text):
        """Set the text from a function, which runs again when the language changes."""
        self.texts[widget] = text
        self._render(widget)

    def _render(self, widget):
        text = self.texts[widget]()
        if isinstance(widget, RoundedButton):
            widget.set_text(text)
        elif isinstance(widget, tk.Label):
            widget.config(text=text)
        else:
            widget.title(text)

    def _on_language_change(self, *_):
        set_language(self.language_var.get())
        for widget in self.texts:
            self._render(widget)
        self._label_context_menu()
        self.quality_toggle.set_values(*quality_choices(self.format_var.get()))
        self._fit_height()
        self.save_settings()

    def _fit_height(self):
        """The window has a fixed size: adjust it to texts that take more or fewer lines."""
        self.root.update_idletasks()
        self.root.geometry(f"{px(WIDTH)}x{self.root.winfo_reqheight()}")

    def _caption(self, parent, key):
        label = tk.Label(parent, bg=BG, fg=MUTED, font=(FONT, 8, "bold"))
        self._show(label, lambda: t(key).upper())
        label.pack(anchor="w", pady=(0, px(6)))

    def _build_form(self):
        form = tk.Frame(self.root, bg=BG)
        form.pack(fill="x", padx=px(PAD), pady=(px(22), 0))

        self._caption(form, "video_link")
        row = tk.Frame(form, bg=BG)
        row.pack(fill="x")
        self.url_var = tk.StringVar()
        self.url_entry = tk.Entry(
            row, textvariable=self.url_var, bg=FIELD, fg=TEXT, insertbackground=TEXT,
            relief="flat", bd=0, highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ACCENT, font=(FONT, 11), selectbackground=ACCENT,
            selectforeground="#ffffff", disabledbackground=FIELD, disabledforeground=MUTED,
        )
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=px(10))
        self.paste_button = RoundedButton(
            row, "", self.paste_url, 84, 42, bg=FIELD, hover=BORDER, outline=BORDER,
            fg=TEXT, radius=10, font=(FONT, 10, "bold"),
        )
        self._show(self.paste_button, lambda: t("paste"))
        self.paste_button.pack(side="left", padx=(px(10), 0))
        self.info_label = tk.Label(form, text=" ", bg=BG, fg=MUTED, font=(FONT, 9),
                                   anchor="w", justify="left")
        self.info_label.pack(fill="x", pady=(px(6), 0))
        self._build_context_menu()
        self.url_var.trace_add("write", self._on_url_change)

        options = tk.Frame(form, bg=BG)
        options.pack(fill="x", pady=(px(12), 0))
        left = tk.Frame(options, bg=BG)
        left.pack(side="left")
        self._caption(left, "format")
        self.format_var = tk.StringVar(value=self.settings["format"])
        self.format_toggle = Segmented(left, self.format_var, downloader.FORMATS)
        self.format_toggle.pack()

        right = tk.Frame(options, bg=BG)
        right.pack(side="right")
        self._caption(right, "quality")
        values, labels = quality_choices(self.format_var.get())
        self.quality_var = tk.StringVar(value=self.qualities[self.format_var.get()])
        self.quality_toggle = Segmented(right, self.quality_var, values,
                                        width=INNER - 180 - 20, labels=labels)
        self.quality_toggle.pack()
        self.format_var.trace_add("write", self._on_format_change)
        self.quality_var.trace_add("write", self._on_quality_change)

        folder = tk.Frame(form, bg=BG)
        folder.pack(fill="x", pady=(px(16), 0))
        self._caption(folder, "save_to")
        self.folder_button = RoundedButton(
            folder, self._folder_text(), self.choose_folder, INNER, 40, bg=FIELD,
            hover=BORDER, outline=BORDER, fg=TEXT, radius=12, font=(FONT, 9),
        )
        self.folder_button.pack()

    def _build_context_menu(self):
        menu = tk.Menu(self.root, tearoff=0, bg=FIELD, fg=TEXT, activebackground=ACCENT,
                       activeforeground="#ffffff", bd=0)
        for event in ("<<Cut>>", "<<Copy>>", "<<Paste>>"):
            menu.add_command(command=lambda e=event: self.url_entry.event_generate(e))
        menu.add_separator()
        menu.add_command(command=lambda: self.url_entry.select_range(0, tk.END))
        self.context_menu = menu
        self._label_context_menu()

        def popup(event):
            if str(self.url_entry.cget("state")) == "normal":
                self.url_entry.focus_set()
                menu.tk_popup(event.x_root, event.y_root)

        for sequence in ("<Button-3>", "<Button-2>", "<Control-Button-1>"):
            self.url_entry.bind(sequence, popup)

    def _label_context_menu(self):
        for index, label in ((0, t("cut")), (1, t("copy")), (2, t("paste")),
                             (4, t("select_all"))):  # 3 is the separator
            self.context_menu.entryconfig(index, label=label)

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
            bottom, bg=CARD, fg=MUTED,
            font=(FONT, 10), anchor="w", justify="left", wraplength=px(INNER - 160),
        )
        self._show(self.status_label, lambda: t("ready"))
        self.status_label.pack(side="left", fill="x", expand=True)
        self.open_label = tk.Label(bottom, bg=CARD, fg=ACCENT,
                                   font=(FONT, 10, "underline"), cursor="hand2")
        self._show(self.open_label, lambda: t("open_folder"))
        self.open_label.bind("<Button-1>", lambda _e: self.open_folder())

    def _build_footer(self):
        footer = tk.Frame(self.root, bg=BG)
        footer.pack(fill="x", padx=px(PAD), pady=(px(14), px(12)))
        note = tk.Label(footer, bg=BG, fg=MUTED, font=(FONT, 8))
        self._show(note, lambda: t("footer_mac" if sys.platform == "darwin" else "footer"))
        note.pack(side="left")
        tk.Label(footer, text="NullPointer Studio", bg=BG, fg=MUTED,
                 font=(FONT, 8)).pack(side="right")
        mark = tk.Canvas(footer, width=px(24), height=px(18), bg=BG, highlightthickness=0, bd=0)
        draw_studio_mark(mark, 0, 0, px(18), MUTED)
        mark.pack(side="right", padx=(0, px(6)))

    # -- helpers --------------------------------------------------------------
    def _folder_text(self):
        path = self.output_dir
        return path if len(path) <= 46 else "..." + path[-43:]

    def _set_status(self, text, color=MUTED):
        self.status_label.config(fg=color)
        self._show(self.status_label, text)

    def _set_info(self, text, color=MUTED):
        self.info_label.config(fg=color)
        self._show(self.info_label, text)

    def _clipboard_text(self):
        try:
            return self.root.clipboard_get().strip()
        except tk.TclError:
            return ""

    def paste_url(self):
        text = self._clipboard_text()
        if text:
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, text)

    def maybe_prefill_from_clipboard(self):
        """Offer a copied YouTube link automatically when the field is empty."""
        if self.busy or self.url_var.get().strip():
            return
        text = self._clipboard_text()
        if downloader.is_youtube_url(text):
            self.url_var.set(text)
            self.url_entry.select_range(0, tk.END)

    def _on_focus_in(self, event):
        if event.widget is self.root:
            self.maybe_prefill_from_clipboard()

    def _on_escape(self, _event):
        if self.busy and not self.cancelling:
            self.cancel_download()

    def _set_url_border(self, color):
        self.url_entry.config(highlightbackground=color,
                              highlightcolor=ERROR if color == ERROR else ACCENT)

    def _on_url_change(self, *_):
        if self.info_job is not None:
            self.root.after_cancel(self.info_job)
            self.info_job = None
        self.info_token += 1
        text = self.url_var.get().strip()
        if not text:
            self._set_url_border(BORDER)
            self._set_info(lambda: " ")
        elif not downloader.looks_like_url(text):
            self._set_url_border(ERROR)
            self._set_info(lambda: t("not_a_link"), ERROR)
        else:
            self._set_url_border(BORDER)
            self._set_info(lambda: t("looking_up"))
            self.info_job = self.root.after(700, self._start_info_lookup)

    def _start_info_lookup(self):
        self.info_job = None
        url = downloader.normalize_url(self.url_var.get())
        token = self.info_token

        def work():
            try:
                result = downloader.fetch_info(url, downloader.find_cookies())
            except Exception:
                result = None
            self.events.put(("info", (token, result)))

        threading.Thread(target=work, daemon=True).start()

    def show_info(self, token, result):
        if token != self.info_token or self.busy:
            return  # the user kept typing, or a download has started
        if not result or not result["title"]:
            self._set_info(lambda: t("no_preview"))
            return
        parts = (downloader.format_duration(result["duration"]), result["uploader"])
        extra = "  \u2022  ".join(x for x in parts if x)
        text = result["title"] + (f"   ({extra})" if extra else "")
        self._set_info(lambda: text if len(text) <= 80 else text[:77] + "...", SUBTLE)

    def check_yt_dlp(self):
        """Runs in its own thread. Offline or without a usable answer nothing changes."""
        for kind, newer in (("app", downloader.newer_app), ("yt-dlp", downloader.newer_yt_dlp)):
            try:
                latest = newer()
            except Exception:
                continue
            if latest:  # a newer app brings a newer yt-dlp too, so one line is enough
                self.events.put((kind, latest))
                return

    def show_update_notice(self, latest, app=False):
        key, current = "update_pip", downloader.yt_dlp_version()
        if app:
            key, current = "new_app", version.APP_VERSION
        elif getattr(sys, "frozen", False):  # yt-dlp is built in, only a newer app has a newer one
            key = "update_app"
        if key != "update_pip":
            self.update_label.config(cursor="hand2")
            self.update_label.bind("<Button-1>", lambda _e: webbrowser.open(RELEASES_URL))
        self._show(self.update_label,
                   lambda: t(key, latest=latest, current=current))
        self.update_label.pack(pady=(0, px(12)))
        self._fit_height()

    def _on_format_change(self, *_):
        fmt = self.format_var.get()
        values, labels = quality_choices(fmt)
        self._switching = True
        self.quality_toggle.set_values(values, labels)
        self.quality_var.set(self.qualities[fmt])
        self._switching = False
        self.quality_toggle.draw()

    def _on_quality_change(self, *_):
        value = self.quality_var.get()
        values, _labels = quality_choices(self.format_var.get())
        if not self._switching and value in values:
            self.qualities[self.format_var.get()] = value

    def save_settings(self):
        settings.save({
            "format": self.format_var.get(),
            "quality_mp3": self.qualities["mp3"],
            "quality_mp4": self.qualities["mp4"],
            "output_dir": self.output_dir,
            "language": self.language_var.get(),
        })

    def on_close(self):
        self.save_settings()
        self.root.destroy()

    def choose_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.output_dir)
        if chosen:
            self.output_dir = os.path.normpath(chosen)
            self.folder_button.set_text(self._folder_text())
            self.save_settings()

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
        for widget in (self.format_toggle, self.quality_toggle, self.paste_button,
                       self.folder_button):
            widget.set_enabled(not busy)
        self.url_entry.config(state="disabled" if busy else "normal")
        if busy:
            self.main_button.style(bg=FIELD, fg=TEXT, hover=BORDER, outline=BORDER)
            self._show(self.main_button, lambda: t("cancel"))
        else:
            self.main_button.style(bg=ACCENT, fg="#ffffff", hover=ACCENT_HOVER)
            self._show(self.main_button, lambda: t("download"))
            self.main_button.set_enabled(True)

    # -- actions --------------------------------------------------------------
    def on_main_button(self):
        if self.busy:
            self.cancel_download()
        else:
            self.start_download()

    def start_download(self):
        url = self.url_var.get().strip()
        if not url:
            self._set_status(lambda: t("paste_first"), ERROR)
            self.url_entry.focus_set()
            return
        if not downloader.looks_like_url(url):
            self._set_status(lambda: t("not_a_link"), ERROR)
            self.url_entry.focus_set()
            return
        if self.worker and self.worker.is_alive():
            return
        self.save_settings()

        self.cancel_event.clear()
        self.cancelling = False
        self.phase = "downloading"
        self.open_label.pack_forget()
        self.percent_label.config(text="0%")
        self._show(self.detail_label, str)
        self.progress_bar.set(0)
        self._set_status(lambda: t("starting"))
        self._set_busy(True)
        self.worker = threading.Thread(
            target=self.run_download,
            args=(downloader.normalize_url(url), self.format_var.get(), self.output_dir,
                  self.quality_var.get()),
            daemon=True,
        )
        self.worker.start()

    def cancel_download(self):
        self.cancelling = True
        self.cancel_event.set()
        self.main_button.set_enabled(False)
        self._show(self.main_button, lambda: t("cancelling"))
        self._set_status(lambda: t("cancelling"))

    def run_download(self, url, fmt, output_dir, quality=None):
        """Runs in the worker thread: only talks to the UI through the queue."""
        try:
            if downloader.find_ffmpeg() is None:
                self.events.put(("phase", "setting_up_ffmpeg"))
                downloader.install_ffmpeg(
                    on_progress=lambda *p: self.events.put(("progress", p)),
                    cancel_event=self.cancel_event,
                )
                self.events.put(("phase", "downloading"))
            title = downloader.download(
                url, fmt, output_dir, downloader.find_cookies(),
                on_progress=lambda *p: self.events.put(("progress", p)),
                on_status=lambda key: self.events.put(("status", key)),
                cancel_event=self.cancel_event,
                quality=quality,
            )
            self.events.put(("done", title))
        except downloader.Cancelled:
            self.events.put(("cancelled", None))
        except Exception as e:  # yt-dlp, ffmpeg or I/O errors alike
            self.events.put(("error", e))

    def poll_events(self):
        """Runs in the Tk thread."""
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "progress":
                    if not self.cancelling:
                        self.show_progress(*payload)
                elif kind == "info":
                    self.show_info(*payload)
                elif kind in ("app", "yt-dlp"):
                    self.show_update_notice(payload, app=kind == "app")
                elif kind == "phase":
                    self.phase = payload
                    if not self.cancelling:
                        self.progress_bar.set(0)
                        self.percent_label.config(text="0%")
                        self._set_status(lambda key=payload: t(key))
                elif kind == "status":
                    if not self.cancelling:
                        self.percent_label.config(text="100%")
                        self._show(self.detail_label, str)
                        self._show(self.root, lambda: f"{t('processing_title')} - YT Downloader")
                        self.progress_bar.start_indeterminate()
                        self._set_status(lambda key=payload: t(key))
                else:
                    self.finish(kind, payload)
        except queue.Empty:
            pass
        self.root.after(POLL_MS, self.poll_events)

    def show_progress(self, percent, speed, eta):
        self.percent_label.config(text=f"{percent:.0f}%")
        self._show(self.root, lambda: f"{percent:.0f}% - YT Downloader")
        self._show(self.detail_label, lambda: (f"{downloader.format_speed(speed)}   •   "
                                               f"{downloader.format_time_left(eta)}"))
        self.progress_bar.set(percent)
        self._set_status(lambda: t(self.phase))

    def finish(self, kind, payload):
        self._set_busy(False)
        self._show(self.root, lambda: "YT Downloader")
        self.progress_bar.set(100 if kind == "done" else 0)
        self._show(self.detail_label, str)
        self.percent_label.config(text="100%" if kind == "done" else "0%")
        if kind == "done":
            self.url_var.set("")
            title = payload if len(payload) <= 70 else payload[:67] + "..."
            self._set_status(lambda: t("saved", title=title), OK)
            self.open_label.pack(side="right", padx=(px(10), 0))
        elif kind == "cancelled":
            self._set_status(lambda: t("cancelled"))
        else:
            self._set_status(lambda: self._error_text(payload), ERROR)

    @staticmethod
    def _error_text(error):
        message = str(error).replace("ERROR: ", "")
        return message if len(message) <= 220 else message[:217] + "..."


if __name__ == "__main__":
    enable_hidpi()
    root = tk.Tk()
    init_scale(root)
    app = App(root)
    if animations_enabled():
        StartScreen(root, app.logo)
    root.mainloop()
