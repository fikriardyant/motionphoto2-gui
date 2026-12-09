from __future__ import annotations

import logging
import os
import platform
import queue
import subprocess
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

import exiftool

from .engine.directory import (
    ConvertOptions,
    convert_directory,
    convert_pair,
    scan_directory,
)
from .settings import (
    GuiSettings,
    apply_safe_preset,
    default_config_path,
    load_settings,
    save_settings,
)
from .validation import exiftool_missing, validate_settings


def open_folder_command(path, system_name=None):
    system_name = system_name or platform.system()
    if system_name == "Windows":
        return None
    if system_name == "Darwin":
        return ["open", str(path)]
    return ["xdg-open", str(path)]


def open_folder(path) -> None:
    command = open_folder_command(path)
    if command is None:
        os.startfile(str(path))
    else:
        subprocess.Popen(command)


class _QueueLogHandler(logging.Handler):
    def __init__(self, queue):
        super().__init__(level=logging.DEBUG)
        self._queue = queue

    def emit(self, record):
        try:
            self._queue.put(("log", self.format(record)))
        except Exception:
            pass


class MotionPhoto2App(tk.Tk):
    def __init__(self, config_path=None):
        super().__init__()
        self.title("MotionPhoto2 GUI")
        self.geometry("820x680")
        self.minsize(640, 520)
        self._config_path = (
            Path(config_path) if config_path else default_config_path()
        )
        self._queue: queue.Queue = queue.Queue()
        self._cancel = threading.Event()
        self._worker: threading.Thread | None = None
        self._close_pending = False
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._log_handler = _QueueLogHandler(self._queue)
        self._log_handler.setFormatter(
            logging.Formatter("%(levelname)s %(name)s: %(message)s")
        )
        root_logger = logging.getLogger()
        self._previous_root_level = root_logger.level
        root_logger.addHandler(self._log_handler)
        root_logger.setLevel(logging.INFO)
        self._apply_styles()
        self._build_vars()
        self._build_ui()
        self._apply_settings(load_settings(self._config_path))
        self._poll_queue()
        if exiftool_missing():
            self._log("ExifTool not found in PATH. Install ExifTool first.")
            self.after(
                300,
                lambda: messagebox.showwarning(
                    "ExifTool missing",
                    "Install ExifTool, then restart this app.",
                ),
            )

    def _apply_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        background = "#F8FAFC"
        surface = "#FFFFFF"
        foreground = "#0F172A"
        muted = "#64748B"
        border = "#64748B"
        primary = "#334155"
        primary_active = "#1E293B"
        hover = "#E2E8F0"
        destructive = "#DC2626"
        font = ("Sans", 9)
        style.configure(
            ".", background=background, foreground=foreground, font=font
        )
        style.configure("TFrame", background=background)
        style.configure(
            "TLabel", background=background, foreground=foreground
        )
        style.configure(
            "Title.TLabel",
            background=background,
            foreground=foreground,
            font=("Sans", 13, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=background,
            foreground=muted,
            font=("Sans", 9),
        )
        style.configure(
            "TRadiobutton",
            background=background,
            foreground=foreground,
            indicatorbackground=surface,
            indicatorforeground=primary,
            padding=(2, 4),
        )
        style.configure(
            "TCheckbutton",
            background=background,
            foreground=foreground,
            indicatorbackground=surface,
            indicatorforeground=primary,
            padding=(2, 3),
        )
        style.configure("Danger.TCheckbutton", foreground=destructive)
        style.map(
            "TCheckbutton",
            background=[("disabled", background)],
            foreground=[("disabled", muted)],
        )
        style.map(
            "Danger.TCheckbutton",
            background=[("disabled", background)],
            foreground=[("disabled", muted)],
        )
        style.configure(
            "TButton",
            background=surface,
            foreground=foreground,
            bordercolor=border,
            focusthickness=1,
            focuscolor=primary,
            padding=(10, 5),
        )
        style.map(
            "TButton",
            background=[("active", hover), ("disabled", hover)],
            foreground=[("disabled", muted)],
        )
        style.configure(
            "Primary.TButton",
            background=primary,
            foreground="#FFFFFF",
            bordercolor=primary,
            focusthickness=1,
            focuscolor=primary,
            padding=(14, 5),
            font=("Sans", 9, "bold"),
        )
        style.map(
            "Primary.TButton",
            background=[("active", primary_active), ("disabled", "#94A3B8")],
            foreground=[("disabled", "#FFFFFF")],
        )
        style.configure(
            "TEntry",
            fieldbackground=surface,
            foreground=foreground,
            bordercolor=border,
            lightcolor=border,
            darkcolor=border,
            padding=(8, 5),
        )
        style.map("TEntry", bordercolor=[("focus", primary)])
        style.configure(
            "TProgressbar",
            troughcolor="#E2E8F0",
            background=primary,
            bordercolor=border,
            thickness=8,
        )

    def _on_close(self) -> None:
        if self._worker is not None and self._worker.is_alive():
            if not self._close_pending:
                self._close_pending = True
                self._cancel.set()
                self._log("Close requested. Finishing the current step first...")
            return
        self.destroy()

    def destroy(self):
        try:
            root_logger = logging.getLogger()
            handler = getattr(self, "_log_handler", None)
            if handler is not None:
                root_logger.removeHandler(handler)
            if hasattr(self, "_previous_root_level"):
                root_logger.setLevel(self._previous_root_level)
        except Exception:
            pass
        try:
            super().destroy()
        except Exception:
            pass

    def _build_vars(self) -> None:
        defaults = GuiSettings()
        self._mode = tk.StringVar(value=defaults.mode)
        self._input_directory = tk.StringVar(value=defaults.input_directory)
        self._output_directory = tk.StringVar(value=defaults.output_directory)
        self._input_image = tk.StringVar(value=defaults.input_image)
        self._input_video = tk.StringVar(value=defaults.input_video)
        self._output_file = tk.StringVar(value=defaults.output_file)
        self._exif_match = tk.BooleanVar(value=defaults.exif_match)
        self._recursive = tk.BooleanVar(value=defaults.recursive)
        self._copy_unmuxed = tk.BooleanVar(value=defaults.copy_unmuxed)
        self._incremental = tk.BooleanVar(value=defaults.incremental_mode)
        self._keep_temp = tk.BooleanVar(value=defaults.keep_temp)
        self._overwrite = tk.BooleanVar(value=defaults.overwrite)
        self._delete_video = tk.BooleanVar(value=defaults.delete_video)
        self._verbose = tk.BooleanVar(value=defaults.verbose)

    def _build_ui(self) -> None:
        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        ttk.Label(
            frame, text="MotionPhoto2 GUI", style="Title.TLabel"
        ).grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(
            frame,
            text="Live Photo pairs to Google Motion Photos",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, columnspan=3, sticky="w")
        ttk.Radiobutton(
            frame, text="Folder mode", variable=self._mode,
            value="folder", command=self._set_mode,
        ).grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Radiobutton(
            frame, text="Single pair mode", variable=self._mode,
            value="single", command=self._set_mode,
        ).grid(row=2, column=1, sticky="w", pady=(10, 0))

        self._folder_frame = ttk.Frame(frame)
        self._folder_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        self._folder_frame.columnconfigure(1, weight=1)
        self._folder_frame.columnconfigure(2, weight=1)
        ttk.Label(self._folder_frame, text="Input folder").grid(row=0, column=0, sticky="w")
        ttk.Entry(self._folder_frame, textvariable=self._input_directory).grid(
            row=0, column=1, sticky="ew"
        )
        ttk.Button(
            self._folder_frame, text="Browse...",
            command=lambda: self._pick_directory(self._input_directory),
        ).grid(row=0, column=2)
        ttk.Label(self._folder_frame, text="Output folder").grid(row=1, column=0, sticky="w")
        ttk.Entry(self._folder_frame, textvariable=self._output_directory).grid(
            row=1, column=1, sticky="ew"
        )
        ttk.Button(
            self._folder_frame, text="Browse...",
            command=lambda: self._pick_directory(self._output_directory),
        ).grid(row=1, column=2)

        self._single_frame = ttk.Frame(frame)
        self._single_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        self._single_frame.columnconfigure(1, weight=1)
        self._single_frame.columnconfigure(2, weight=1)
        image_types = [("Images", "*.heic *.heif *.avif *.jpg *.jpeg"), ("All files", "*.*")]
        video_types = [("Videos", "*.mov *.mp4"), ("All files", "*.*")]
        ttk.Label(self._single_frame, text="Image file").grid(row=0, column=0, sticky="w")
        ttk.Entry(self._single_frame, textvariable=self._input_image).grid(
            row=0, column=1, sticky="ew"
        )
        ttk.Button(
            self._single_frame, text="Browse...",
            command=lambda: self._pick_file(self._input_image, image_types),
        ).grid(row=0, column=2)
        ttk.Label(self._single_frame, text="Video file").grid(row=1, column=0, sticky="w")
        ttk.Entry(self._single_frame, textvariable=self._input_video).grid(
            row=1, column=1, sticky="ew"
        )
        ttk.Button(
            self._single_frame, text="Browse...",
            command=lambda: self._pick_file(self._input_video, video_types),
        ).grid(row=1, column=2)
        ttk.Label(self._single_frame, text="Output file").grid(row=2, column=0, sticky="w")
        ttk.Entry(self._single_frame, textvariable=self._output_file).grid(
            row=2, column=1, sticky="ew"
        )
        ttk.Button(
            self._single_frame, text="Browse...",
            command=self._pick_output_file,
        ).grid(row=2, column=2)

        checks = ttk.Frame(frame)
        checks.grid(row=4, column=0, columnspan=3, sticky="w", pady=(12, 0))
        options = [
            ("Match by EXIF", self._exif_match),
            ("Recursive", self._recursive),
            ("Copy Unmuxed", self._copy_unmuxed),
            ("Incremental Mode", self._incremental),
            ("Keep Temp", self._keep_temp),
            ("Overwrite", self._overwrite),
            ("Delete Video", self._delete_video),
            ("Verbose", self._verbose),
        ]
        self._folder_only_checks = {}
        for index, (label, variable) in enumerate(options):
            check_style = (
                "Danger.TCheckbutton"
                if label in {"Overwrite", "Delete Video"}
                else "TCheckbutton"
            )
            widget = ttk.Checkbutton(
                checks, text=label, variable=variable, style=check_style
            )
            widget.grid(
                row=index // 3, column=index % 3, sticky="w", padx=(0, 12)
            )
            if label in {"Recursive", "Copy Unmuxed", "Incremental Mode"}:
                self._folder_only_checks[label] = widget

        buttons = ttk.Frame(frame)
        buttons.grid(row=5, column=0, columnspan=3, sticky="w", pady=(14, 0))
        self._preset_button = ttk.Button(
            buttons, text="Safe Google Photos Preset", command=self._apply_preset
        )
        self._preset_button.pack(side="left")
        self._preview_button = ttk.Button(
            buttons, text="Preview Scan", command=self._preview
        )
        self._preview_button.pack(side="left", padx=(6, 0))
        self._run_button = ttk.Button(
            buttons, text="Run", command=self._run, style="Primary.TButton"
        )
        self._run_button.pack(side="left", padx=(6, 0))
        self._cancel_button = ttk.Button(
            buttons, text="Cancel", command=self._cancel_run, state="disabled"
        )
        self._cancel_button.pack(side="left", padx=(6, 0))
        self._open_button = ttk.Button(
            buttons, text="Open Output Folder...",
            command=self._open_output, state="disabled",
        )
        self._open_button.pack(side="left", padx=(6, 0))

        self._progress = ttk.Progressbar(frame, mode="determinate", maximum=100)
        self._progress.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(12, 0))

        self._log_text = scrolledtext.ScrolledText(
            frame,
            height=16,
            wrap="word",
            bg="#FFFFFF",
            fg="#0F172A",
            font=("Monospace", 9),
            insertbackground="#334155",
            selectbackground="#BFDBFE",
            selectforeground="#0F172A",
            relief="flat",
            borderwidth=1,
            highlightthickness=1,
            highlightbackground="#64748B",
            highlightcolor="#334155",
        )
        self._log_text.grid(row=7, column=0, columnspan=3, sticky="nsew", pady=(10, 0))
        frame.rowconfigure(7, weight=1)
        scrollbar = getattr(self._log_text, "scrollbar", None)
        if scrollbar is not None:
            scrollbar.configure(
                bg="#FFFFFF",
                troughcolor="#F8FAFC",
                activebackground="#94A3B8",
                highlightthickness=0,
            )

    def _set_mode(self) -> None:
        if self._mode.get() == "single":
            self._folder_frame.grid_forget()
            self._single_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
            state = "disabled"
        else:
            self._single_frame.grid_forget()
            self._folder_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
            state = "normal"
        for widget in self._folder_only_checks.values():
            widget.configure(state=state)

    def _log(self, message) -> None:
        self._log_text.insert("end", f"{message}\n")
        self._log_text.see("end")

    def _queue_log(self, message) -> None:
        self._queue.put(("log", str(message)))

    def _queue_progress(self, current: int, total: int) -> None:
        self._queue.put(("progress", (current, total)))

    def _collect_settings(self) -> GuiSettings:
        return GuiSettings(
            mode=self._mode.get(),
            input_directory=self._input_directory.get(),
            output_directory=self._output_directory.get(),
            input_image=self._input_image.get(),
            input_video=self._input_video.get(),
            output_file=self._output_file.get(),
            exif_match=self._exif_match.get(),
            recursive=self._recursive.get(),
            copy_unmuxed=self._copy_unmuxed.get(),
            incremental_mode=self._incremental.get(),
            keep_temp=self._keep_temp.get(),
            overwrite=self._overwrite.get(),
            delete_video=self._delete_video.get(),
            verbose=self._verbose.get(),
        )

    def _apply_settings(self, settings: GuiSettings) -> None:
        self._mode.set(settings.mode)
        self._input_directory.set(settings.input_directory)
        self._output_directory.set(settings.output_directory)
        self._input_image.set(settings.input_image)
        self._input_video.set(settings.input_video)
        self._output_file.set(settings.output_file)
        self._exif_match.set(settings.exif_match)
        self._recursive.set(settings.recursive)
        self._copy_unmuxed.set(settings.copy_unmuxed)
        self._incremental.set(settings.incremental_mode)
        self._keep_temp.set(settings.keep_temp)
        self._overwrite.set(settings.overwrite)
        self._delete_video.set(settings.delete_video)
        self._verbose.set(settings.verbose)
        self._set_mode()

    def _save_settings(self) -> GuiSettings:
        settings = self._collect_settings()
        try:
            save_settings(self._config_path, settings)
        except OSError as exc:
            self._log(f"Warning: could not save settings ({exc}).")
        return settings

    def _apply_preset(self) -> None:
        self._apply_settings(apply_safe_preset(self._collect_settings()))
        self._save_settings()
        self._log("Safe Google Photos preset applied.")

    def _pick_directory(self, variable: tk.StringVar) -> None:
        current = variable.get()
        initialdir = current if current and Path(current).is_dir() else None
        picked = filedialog.askdirectory(initialdir=initialdir)
        if picked:
            variable.set(picked.replace("/", os.sep))

    def _pick_file(self, variable: tk.StringVar, file_types) -> None:
        current = variable.get()
        parent = Path(current).parent if current else None
        initial_dir = str(parent) if parent is not None and parent.is_dir() else None
        picked = filedialog.askopenfilename(
            filetypes=file_types, initialdir=initial_dir
        )
        if picked:
            variable.set(picked.replace("/", os.sep))

    def _pick_output_file(self) -> None:
        image = self._input_image.get()
        initial_dir = str(Path(image).parent) if image else None
        initial_file = ""
        suffix = ".jpg"
        if image:
            source = Path(image)
            suffix = source.suffix or ".jpg"
            initial_file = f"{source.stem}.LIVE{suffix}"
        picked = filedialog.asksaveasfilename(
            initialdir=initial_dir,
            initialfile=initial_file,
            defaultextension=suffix,
        )
        if picked:
            self._output_file.set(picked.replace("/", os.sep))

    def _validated_settings(self):
        settings = self._save_settings()
        errors = validate_settings(settings)
        if errors:
            messagebox.showerror("Check settings", "\n".join(errors))
            return None
        if exiftool_missing():
            messagebox.showerror(
                "ExifTool missing",
                "Install ExifTool and add it to PATH first.",
            )
            return None
        return settings

    def _start_worker(self, target, cancellable=False) -> None:
        if self._worker is not None and self._worker.is_alive():
            return
        self._cancel.clear()
        self._progress["maximum"] = 100
        self._progress["value"] = 0
        self._preset_button.configure(state="disabled")
        self._preview_button.configure(state="disabled")
        self._run_button.configure(state="disabled")
        self._cancel_button.configure(
            state="normal" if cancellable else "disabled"
        )

        def runner():
            try:
                result = target()
                self._queue.put(("done", result))
            except Exception as exc:
                self._queue.put(("error", f"{type(exc).__name__}: {exc}"))

        self._worker = threading.Thread(target=runner, daemon=True)
        self._worker.start()

    def _preview(self) -> None:
        settings = self._validated_settings()
        if settings is None:
            return
        if settings.mode == "single":
            def job():
                if not settings.exif_match:
                    return ("pair_check", "Pair ready. EXIF matching is off.")
                with exiftool.ExifToolHelper() as et:
                    records = et.get_metadata(
                        [settings.input_image, settings.input_video]
                    )
                    if len(records) != 2:
                        return (
                            "pair_check",
                            "Could not read metadata for both files.",
                        )
                    by_source = {}
                    for rec in records:
                        source = rec.get("SourceFile")
                        if source:
                            by_source[Path(source).resolve().as_posix()] = rec

                    def _cid(path, key):
                        rec = by_source.get(Path(path).resolve().as_posix())
                        if rec is None:
                            return ""
                        value = rec.get(key)
                        if value is None:
                            value = rec.get(key.rsplit(":", 1)[-1])
                        return "" if value is None else str(value).strip()

                    image_id = _cid(
                        settings.input_image, "MakerNotes:ContentIdentifier"
                    )
                    video_id = _cid(
                        settings.input_video, "QuickTime:ContentIdentifier"
                    )
                    if image_id and image_id == video_id:
                        return ("pair_check", "Files match by ContentIdentifier.")
                    return (
                        "pair_check",
                        "Files do not match by ContentIdentifier.",
                    )

            self._start_worker(job)
            return

        def job():
            with exiftool.ExifToolHelper() as et:
                result = scan_directory(
                    settings.input_directory,
                    recursive=settings.recursive,
                    exif_match=settings.exif_match,
                    et=et,
                )
            return ("scan", result)

        self._start_worker(job)

    def _run(self) -> None:
        settings = self._validated_settings()
        if settings is None:
            return
        if settings.mode == "single":
            def job():
                with exiftool.ExifToolHelper() as et:
                    convert_pair(
                        settings.input_image,
                        settings.input_video,
                        settings.output_file or None,
                        et=et,
                        delete_video=settings.delete_video,
                        overwrite=settings.overwrite,
                        keep_temp=settings.keep_temp,
                        verbose=settings.verbose,
                    )
                return ("pair_done", None)

            self._start_worker(job)
            return

        def job():
            options = ConvertOptions(
                output_directory=settings.output_directory or None,
                exif_match=settings.exif_match,
                recursive=settings.recursive,
                copy_unmuxed=settings.copy_unmuxed,
                incremental_mode=settings.incremental_mode,
                delete_video=settings.delete_video,
                overwrite=settings.overwrite,
                keep_temp=settings.keep_temp,
                verbose=settings.verbose,
            )
            with exiftool.ExifToolHelper() as et:
                summary = convert_directory(
                    settings.input_directory,
                    options,
                    et=et,
                    log=self._queue_log,
                    progress=self._queue_progress,
                    cancel_event=self._cancel,
                )
            return ("convert", summary)

        self._start_worker(job, cancellable=True)

    def _cancel_run(self) -> None:
        self._cancel.set()
        self._log("Cancel requested. Stopping after the current file.")

    def _open_output(self) -> None:
        settings = self._collect_settings()
        if settings.mode == "single":
            target = settings.output_file or settings.input_image
            path = str(Path(target).parent) if target else ""
        else:
            path = settings.output_directory or settings.input_directory
        if not path or not Path(path).exists():
            messagebox.showerror("Open output", "Output folder does not exist yet.")
            return
        try:
            open_folder(path)
        except OSError as exc:
            messagebox.showerror("Open output", str(exc))

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "log":
                    self._log(payload)
                elif kind == "progress":
                    current, total = payload
                    if total > 0:
                        self._progress["maximum"] = total
                        self._progress["value"] = current
                elif kind == "done":
                    self._on_done(payload)
                    if getattr(self, "_close_pending", False):
                        break
                elif kind == "error":
                    self._finish_worker()
                    if getattr(self, "_close_pending", False):
                        break
                    self._log(f"ERROR: {payload}")
                    messagebox.showerror("Error", payload)
        except queue.Empty:
            pass
        finally:
            try:
                if self.winfo_exists():
                    self.after(100, self._poll_queue)
            except tk.TclError:
                pass

    def _finish_worker(self) -> None:
        self._worker = None
        self._preview_button.configure(state="normal")
        self._run_button.configure(state="normal")
        self._cancel_button.configure(state="disabled")
        self._preset_button.configure(state="normal")
        if getattr(self, "_close_pending", False):
            self.destroy()
            return

    def _on_done(self, payload) -> None:
        self._finish_worker()
        if getattr(self, "_close_pending", False):
            return
        kind, data = payload
        if kind == "scan":
            self._log(f"Matched pairs: {len(data.pairs)}")
            for image, video in data.pairs:
                self._log(f"PAIR  {image}  +  {video}")
            for label, items in (
                ("Already Motion Photos", data.already_motion),
                ("Unpaired images", data.unpaired_images),
                ("Unpaired videos", data.unpaired_videos),
                ("Unsupported files", data.unsupported),
            ):
                self._log(f"{label}: {len(items)}")
                for item in items:
                    self._log(f"  {item}")
            messagebox.showinfo("Preview Scan", "Scan finished. See the log pane.")
        elif kind == "pair_check":
            self._log(f"Preview: {data}")
            messagebox.showinfo("Preview Scan", data)
        elif kind == "pair_done":
            self._log("Conversion finished.")
            self._open_button.configure(state="normal")
            messagebox.showinfo("Done", "Conversion finished.")
        elif kind == "convert":
            summary = data
            self._log(
                f"Done. Converted: {summary.converted}, "
                f"Skipped: {summary.skipped}, Failed: {summary.failed}, "
                f"Copied: {summary.copied}"
            )
            if summary.cancelled:
                self._log("Run stopped early by Cancel.")
            self._open_button.configure(state="normal")
            messagebox.showinfo(
                "Done",
                f"Converted: {summary.converted}\n"
                f"Skipped: {summary.skipped}\n"
                f"Failed: {summary.failed}\n"
                f"Copied: {summary.copied}",
            )


def main() -> None:
    MotionPhoto2App().mainloop()


if __name__ == "__main__":
    main()
