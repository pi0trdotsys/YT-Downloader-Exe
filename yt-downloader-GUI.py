import queue
import threading
import tkinter as tk
import tkinter.font as tkFont
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

import downloader

BG = "#99494C"
POLL_MS = 100


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.worker = None
        self.cancel_event = threading.Event()
        self.output_dir = downloader.default_output_dir()

        root.title("YT Downloader")
        root.geometry("600x400")

        try:
            self.font = tkFont.Font(family="Roboto Mono", size=12)
        except tk.TclError:
            self.font = tkFont.nametofont("TkDefaultFont")

        self.bg_photo = ImageTk.PhotoImage(
            Image.open(downloader.resource_path("bg.jpg"))
        )
        tk.Label(root, image=self.bg_photo).place(relwidth=1, relheight=1)

        tk.Label(
            root, bg=BG, width=444, text="Enter URL from YouTube:", font=self.font
        ).pack(pady=5)
        self.url_entry = tk.Entry(root, width=60)
        self.url_entry.pack(pady=5)

        self.format_var = tk.StringVar(value="mp3")
        for fmt in downloader.FORMATS:
            tk.Radiobutton(
                root, bg=BG, text=fmt, variable=self.format_var,
                value=fmt, font=self.font,
            ).pack(pady=2)

        self.folder_button = tk.Button(
            root, text=self._folder_text(), font=self.font, command=self.choose_folder
        )
        self.folder_button.pack(pady=5)

        self.progress_label = tk.Label(
            root, bg=BG, text="Progress: 0%", font=self.font
        )
        self.progress_label.pack(pady=5)
        self.progress_bar = ttk.Progressbar(
            root, orient="horizontal", length=444, mode="determinate"
        )
        self.progress_bar.pack(pady=5)

        self.button_photo = tk.PhotoImage(file=downloader.resource_path("button4.png"))
        self.download_button = tk.Button(
            root, image=self.button_photo, text="Download", font=self.font,
            width=186, height=29, command=self.start_download,
        )
        self.download_button.pack(pady=(10, 4))
        self.cancel_button = tk.Button(
            root, text="Cancel", font=self.font, state="disabled",
            command=self.cancel_download,
        )
        self.cancel_button.pack(pady=2)

        root.after(POLL_MS, self.poll_events)

    def _folder_text(self):
        path = self.output_dir
        return "Save to: " + (path if len(path) <= 40 else "..." + path[-37:])

    def choose_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.output_dir)
        if chosen:
            self.output_dir = chosen
            self.folder_button.config(text=self._folder_text())

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showerror("Error", "URL cannot be empty.")
            return
        if self.worker and self.worker.is_alive():
            return

        self.cancel_event.clear()
        self.download_button.config(state="disabled")
        self.cancel_button.config(state="normal")
        self.worker = threading.Thread(
            target=self.run_download,
            args=(url, self.format_var.get(), self.output_dir),
            daemon=True,
        )
        self.worker.start()

    def cancel_download(self):
        self.cancel_event.set()
        self.cancel_button.config(state="disabled")
        self.progress_label.config(text="Cancelling...")

    def run_download(self, url, fmt, output_dir):
        """Runs in the worker thread: only talks to the UI through the queue."""
        try:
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
                    percent, speed, eta = payload
                    eta_text = f"{eta}s" if eta is not None else "N/A"
                    self.progress_label.config(
                        text=f"Downloading: {percent:.1f}% | "
                        f"Speed: {downloader.format_speed(speed)} | ETA: {eta_text}"
                    )
                    self.progress_bar["value"] = percent
                elif kind == "status":
                    if not self.cancel_event.is_set():
                        self.progress_label.config(text=payload)
                    self.progress_bar["value"] = 100
                else:
                    self.finish(kind, payload)
        except queue.Empty:
            pass
        self.root.after(POLL_MS, self.poll_events)

    def finish(self, kind, payload):
        self.download_button.config(state="normal")
        self.cancel_button.config(state="disabled")
        self.progress_label.config(
            text="Cancelled." if kind == "cancelled" else "Progress: 0%"
        )
        self.progress_bar["value"] = 0
        if kind == "cancelled":
            return
        if kind == "done":
            self.url_entry.delete(0, tk.END)
            messagebox.showinfo("Success", f"Downloaded: {payload}")
        else:
            messagebox.showerror("Download Error", payload)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
