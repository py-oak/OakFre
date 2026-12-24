#!/usr/bin/python3
import math
import os
import signal
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


def probe_duration(media):
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                media,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        duration = float(result.stdout.strip())
        return duration if math.isfinite(duration) and duration > 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def format_time(seconds):
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02}:{seconds:02}"
    return f"{minutes}:{seconds:02}"


class OakFre:
    background = "#111820"
    panel = "#1c2834"
    foreground = "#e9f1f5"
    muted = "#9bb0bb"
    accent = "#83d6bb"

    def __init__(self, root, media=None):
        self.root = root
        self.root.title("OakFre")
        self.root.configure(bg=self.background)
        self.root.minsize(440, 265)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.media = None
        self.duration = None
        self.position = 0.0
        self.started_at = None
        self.process = None
        self.paused = False
        self.dragging = False
        self.volume = tk.IntVar(value=80)
        self.status = tk.StringVar(value="Choose a media file to begin")
        self.clock = tk.StringVar(value="0:00 / --:--")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Oak.Horizontal.TScale",
            background=self.panel,
            troughcolor="#344553",
            sliderthickness=14,
        )

        self._build_ui()
        if media:
            self.open_media(media)
        self.root.after(200, self._tick)

    def _build_ui(self):
        header = tk.Frame(self.root, bg=self.background, padx=22, pady=18)
        header.pack(fill="x")
        tk.Label(
            header,
            text="OAKFRE",
            bg=self.background,
            fg=self.accent,
            font=("TkDefaultFont", 18, "bold"),
        ).pack(anchor="w")
        self.media_label = tk.Label(
            header,
            text="Independent media player",
            bg=self.background,
            fg=self.foreground,
            font=("TkDefaultFont", 10),
            anchor="w",
        )
        self.media_label.pack(fill="x", pady=(5, 0))

        panel = tk.Frame(self.root, bg=self.panel, padx=18, pady=16)
        panel.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.seek = ttk.Scale(
            panel,
            from_=0,
            to=1,
            orient="horizontal",
            style="Oak.Horizontal.TScale",
            command=self._preview_seek,
        )
        self.seek.pack(fill="x")
        self.seek.bind("<ButtonPress-1>", self._begin_seek)
        self.seek.bind("<ButtonRelease-1>", self._finish_seek)

        clock_row = tk.Frame(panel, bg=self.panel)
        clock_row.pack(fill="x", pady=(3, 10))
        tk.Label(
            clock_row,
            textvariable=self.clock,
            bg=self.panel,
            fg=self.muted,
            font=("TkDefaultFont", 9),
        ).pack(side="left")
        tk.Label(
            clock_row,
            textvariable=self.status,
            bg=self.panel,
            fg=self.muted,
            font=("TkDefaultFont", 9),
        ).pack(side="right")

        controls = tk.Frame(panel, bg=self.panel)
        controls.pack(fill="x")
        self.play_button = self._button(controls, "Play", self.toggle_play)
        self.play_button.pack(side="left")
        self._button(controls, "Stop", self.stop).pack(side="left", padx=(8, 0))
        self._button(controls, "Open file", self.choose_file).pack(side="left", padx=(8, 0))

        tk.Label(
            controls,
            text="Volume",
            bg=self.panel,
            fg=self.muted,
            font=("TkDefaultFont", 9),
        ).pack(side="left", padx=(20, 7))
        volume = ttk.Scale(
            controls,
            from_=0,
            to=100,
            orient="horizontal",
            variable=self.volume,
            style="Oak.Horizontal.TScale",
        )
        volume.pack(side="left", fill="x", expand=True)
        volume.bind("<ButtonRelease-1>", self._finish_volume)

    def _button(self, parent, label, command):
        return tk.Button(
            parent,
            text=label,
            command=command,
            bg="#2b3b48",
            fg=self.foreground,
            activebackground="#405966",
            activeforeground=self.foreground,
            relief="flat",
            padx=12,
            pady=7,
            borderwidth=0,
            highlightthickness=0,
        )

    def choose_file(self):
        media = filedialog.askopenfilename(
            title="Open media",
            filetypes=[
                ("Media files", "*.mkv *.mp4 *.webm *.avi *.mov *.mp3 *.flac *.ogg *.wav"),
                ("All files", "*"),
            ],
        )
        if media:
            self.open_media(media)

    def open_media(self, media):
        if not media:
            return
        self.stop()
        self.media = media
        self.duration = probe_duration(media)
        self.position = 0.0
        self.seek.configure(to=max(self.duration or 1, 1))
        self.seek.state(["!disabled"] if self.duration else ["disabled"])
        self.seek.set(0)
        self.media_label.configure(text=os.path.basename(media) or media)
        self._update_clock()
        self._launch()

    def _launch(self):
        if not self.media:
            return
        command = ["ffplay", "-hide_banner", "-loglevel", "warning", "-autoexit"]
        if self.position > 0:
            command.extend(["-ss", f"{self.position:.3f}"])
        command.extend(
            [
                "-volume",
                str(self.volume.get()),
                "-window_title",
                f"OakFre — {os.path.basename(self.media) or self.media}",
                self.media,
            ]
        )
        try:
            self.process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as error:
            self.process = None
            self.status.set("Unable to start playback")
            messagebox.showerror("OakFre", f"Could not start FFplay:\n{error}")
            return

        self.paused = False
        self.started_at = time.monotonic()
        self.status.set("Playing")
        self.play_button.configure(text="Pause")

    def toggle_play(self):
        if not self.media:
            self.choose_file()
            return
        if self.process is None or self.process.poll() is not None:
            self._launch()
            return
        try:
            if self.paused:
                self.process.send_signal(signal.SIGCONT)
                self.started_at = time.monotonic()
                self.paused = False
                self.status.set("Playing")
                self.play_button.configure(text="Pause")
            else:
                self.position = self._current_position()
                self.process.send_signal(signal.SIGSTOP)
                self.paused = True
                self.status.set("Paused")
                self.play_button.configure(text="Play")
            self._update_clock()
        except ProcessLookupError:
            self._clear_finished()

    def stop(self):
        self._terminate_process()
        self.paused = False
        self.position = 0.0
        self.play_button.configure(text="Play")
        self.status.set("Stopped" if self.media else "Choose a media file to begin")
        self.seek.set(0)
        self._update_clock()

    def _begin_seek(self, _event):
        self.dragging = True

    def _preview_seek(self, value):
        if self.dragging and self.duration:
            self.clock.set(f"{format_time(float(value))} / {format_time(self.duration)}")

    def _finish_seek(self, _event):
        if not self.dragging:
            return
        self.dragging = False
        if not self.media or not self.duration:
            return
        self.position = min(float(self.seek.get()), self.duration)
        was_paused = self.paused
        self._terminate_process()
        self._launch()
        if was_paused and self.process and self.process.poll() is None:
            self.process.send_signal(signal.SIGSTOP)
            self.paused = True
            self.started_at = None
            self.status.set("Paused")
            self.play_button.configure(text="Play")
        self._update_clock()

    def _finish_volume(self, _event):
        if not self.media or not self.process or self.process.poll() is not None:
            return
        was_paused = self.paused
        self.position = self._current_position()
        self._terminate_process()
        self._launch()
        if was_paused and self.process and self.process.poll() is None:
            self.process.send_signal(signal.SIGSTOP)
            self.paused = True
            self.started_at = None
            self.status.set("Paused")
            self.play_button.configure(text="Play")

    def _terminate_process(self):
        process, self.process = self.process, None
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        self.started_at = None

    def _current_position(self):
        if self.started_at is not None and not self.paused:
            return self.position + (time.monotonic() - self.started_at)
        return self.position

    def _update_clock(self):
        position = self._current_position()
        if self.duration:
            self.clock.set(f"{format_time(position)} / {format_time(self.duration)}")
            if not self.dragging:
                self.seek.set(min(position, self.duration))
        else:
            self.clock.set(f"{format_time(position)} / --:--")

    def _clear_finished(self):
        self.process = None
        self.paused = False
        self.position = 0.0
        self.started_at = None
        self.seek.set(0)
        self.play_button.configure(text="Play")
        self.status.set("Playback ended")

    def _tick(self):
        if self.process and self.process.poll() is not None:
            self._clear_finished()
        self._update_clock()
        self.root.after(200, self._tick)

    def close(self):
        self._terminate_process()
        self.root.destroy()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) > 1:
        print("Usage: oakfre-player [MEDIA_FILE_OR_URL]", file=sys.stderr)
        return 2
    root = tk.Tk()
    OakFre(root, argv[0] if argv else None)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
