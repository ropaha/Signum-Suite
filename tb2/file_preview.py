"""Read-only text and design preview for a selected Signum document."""
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, font as tkfont

from PIL import Image, ImageOps, ImageTk

from tb2.counter import structural_counter_lines
from tb2.i18n import _ as tr
from tb2.result_rows import configure_result_rows, row_tags
from tb2.window_geometry import remember_window
from tb2.app_identity import apply_window_icon


def decode_glyphs(glyphs):
    """Use the observed OEM encoding; Signum FA represents a space."""
    return bytes(glyphs).replace(b"\xfa", b" ").decode("cp850")


def read_preview(path):
    lines, warnings = structural_counter_lines(Path(path).read_bytes())
    return [(font, decode_glyphs(glyphs)) for font, glyphs in lines], warnings


def read_design(path):
    source = Path(path)
    jpg = source.with_suffix(".jpg")
    if not jpg.is_file():
        jpg = next((p for p in source.parent.iterdir()
                    if p.stem.casefold() == source.stem.casefold()
                    and p.suffix.casefold() == ".jpg" and p.is_file()), None)
    if jpg is None:
        return None, False
    with Image.open(jpg) as image:
        return image.convert("RGB"), jpg.stat().st_mtime_ns < source.stat().st_mtime_ns


def has_preview_text(rows):
    return any(len(text.replace(" ", "")) >= 3 for _, text in rows)


def scale_design(image, width, height):
    return ImageOps.contain(image, (width, height), Image.Resampling.LANCZOS)


class FilePreview(tk.Toplevel):
    def __init__(self, parent, open_file):
        super().__init__(parent)
        self.title(tr("Dateivorschau"))
        apply_window_icon(self)
        self.minsize(680, 480)
        remember_window(self, "file_preview", parent=parent)
        self.path = None
        self.running = False
        self.results = queue.Queue()
        self.timer = None
        self.resize_timer = None
        self.design = None
        self.photo = None
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        self.filename = ttk.Label(frame, wraplength=650)
        self.filename.pack(fill="x", pady=(0, 8))
        self.tabs = ttk.Notebook(frame)
        table = ttk.Frame(self.tabs)
        self.tabs.add(table, text=tr("Schrifttexte"))
        self.design_frame = ttk.Frame(self.tabs)
        self.tabs.add(self.design_frame, text=tr("Entwurf"), state="disabled")
        self.image_label = ttk.Label(self.design_frame, anchor="center")
        self.image_label.place(relwidth=1, relheight=1)
        self.design_frame.bind("<Configure>", self._schedule_design_render)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(table, columns=("font", "text"), show="headings")
        configure_result_rows(self.tree)
        self.tree.heading("font", text=tr("Schrift"))
        self.tree.heading("text", text=tr("Text"))
        self.tree.column("font", width=200, minwidth=80, stretch=False)
        self.tree.column("text", width=500, minwidth=100, stretch=False)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.status = ttk.Label(table, wraplength=650)
        self.status.grid(row=2, column=0, columnspan=2, sticky="ew", pady=8)
        actions = ttk.Frame(frame)
        actions.pack(side="bottom", fill="x", pady=(8, 0))
        self.open_button = ttk.Button(actions, text=tr("Datei öffnen"),
                                      command=lambda: open_file(self.path) if self.path else None)
        self.open_button.pack(side="left", padx=4)
        ttk.Button(actions, text=tr("Schließen"), command=self.destroy).pack(side="left", padx=4)
        self.design_notice = ttk.Label(actions, foreground="#b45309")
        self.design_notice.pack(side="left", padx=8)
        self.tabs.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda event: self.destroy())
        self.select(None)

    def select(self, path):
        if path == self.path and path is not None:
            return
        self._cancel_design_render()
        self.path = path
        self.design = None
        self.photo = None
        self.image_label.configure(image="")
        self.design_notice.configure(text="")
        self.tabs.select(0)
        self.tabs.tab(1, state="disabled")
        self.filename.configure(text=path or "")
        self.tree.delete(*self.tree.get_children())
        self.open_button.configure(state="normal" if path else "disabled")
        self.status.configure(text=tr("Datei wird gelesen …") if path else tr("Datei auswählen"))
        if not self.running and path:
            self._start()

    def _start(self):
        path = self.path
        self.running = True

        def worker():
            try:
                rows, warnings = read_preview(path)
                error = None
            except Exception as exc:
                rows, warnings, error = [], [], str(exc)
            try:
                design, stale = read_design(path)
                design_error = False
            except Exception:
                design, stale, design_error = None, False, True
            self.results.put((path, rows, warnings, error, design, stale, design_error))

        threading.Thread(target=worker, daemon=True).start()
        self.timer = self.after(40, self._poll)

    def _poll(self):
        self.timer = None
        try:
            path, rows, warnings, error, design, stale, design_error = self.results.get_nowait()
        except queue.Empty:
            self.timer = self.after(40, self._poll)
            return
        self.running = False
        if path != self.path:
            if self.path:
                self._start()
            return
        self.design = design
        if design is not None:
            self.tabs.tab(1, state="normal")
            if not has_preview_text(rows):
                self.tabs.select(1)
            if stale:
                self.design_notice.configure(text=tr("Entwurf möglicherweise veraltet."))
            self._render_design()
        elif design_error:
            self.design_notice.configure(text=tr("Entwurf nicht lesbar."))
        else:
            self.design_notice.configure(text=tr("Kein Entwurf gefunden."))
        for index, row in enumerate(rows):
            self.tree.insert("", "end", values=row, tags=row_tags(index))
        self._fit_columns(rows)
        if error is not None:
            self.status.configure(text=f"{tr('Fehler')}: {error}")
        elif warnings:
            self.status.configure(text=tr("Text möglicherweise unvollständig."))
        elif not rows:
            self.status.configure(text=tr("Keine Textzeilen erkannt."))
        else:
            self.status.configure(text="")

    def _cancel_design_render(self):
        if self.resize_timer is not None:
            self.after_cancel(self.resize_timer)
            self.resize_timer = None

    def _schedule_design_render(self, event=None):
        self._cancel_design_render()
        if self.design is not None:
            self.resize_timer = self.after(150, self._render_design)

    def _render_design(self):
        self._cancel_design_render()
        if self.design is None:
            return
        width = self.design_frame.winfo_width()
        height = self.design_frame.winfo_height()
        if width < 2 or height < 2:
            return
        image = scale_design(self.design, width, height)
        self.photo = ImageTk.PhotoImage(image, master=self)
        self.image_label.configure(image=self.photo)

    def _fit_columns(self, rows):
        style = ttk.Style(self)
        body = tkfont.Font(root=self, font=style.lookup("Treeview", "font") or "TkDefaultFont")
        heading = tkfont.Font(root=self, font=style.lookup("Treeview.Heading", "font") or "TkHeadingFont")
        for index, column in enumerate(("font", "text")):
            width = max(heading.measure(self.tree.heading(column, "text")) + 32,
                        max((body.measure(row[index]) for row in rows), default=0) + 24,
                        int(self.tree.column(column, "minwidth")))
            self.tree.column(column, width=width)

    def destroy(self):
        self._cancel_design_render()
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        super().destroy()
