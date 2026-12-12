"""Read-only text preview for a selected Signum document."""
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, font as tkfont

from tb2.counter import counter_lines
from tb2.i18n import _ as tr
from tb2.result_rows import configure_result_rows, row_tags
from tb2.window_position import center_window
from tb2.app_identity import apply_window_icon


def decode_glyphs(glyphs):
    """Use the observed OEM encoding; Signum FA represents a space."""
    return bytes(glyphs).replace(b"\xfa", b" ").decode("cp850")


def read_preview(path):
    lines, warnings = counter_lines(Path(path).read_bytes(), "fast")
    return [(font, decode_glyphs(glyphs)) for font, glyphs in lines], warnings


class FilePreview(tk.Toplevel):
    def __init__(self, parent, open_file):
        super().__init__(parent)
        self.title(tr("Dateivorschau"))
        apply_window_icon(self)
        self.minsize(480, 300)
        center_window(self, *self.minsize())
        self.path = None
        self.running = False
        self.results = queue.Queue()
        self.timer = None
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        self.filename = ttk.Label(frame, wraplength=650)
        self.filename.pack(fill="x", pady=(0, 8))
        table = ttk.Frame(frame)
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
        self.status = ttk.Label(frame, wraplength=650)
        self.status.pack(side="bottom", fill="x", pady=8)
        actions = ttk.Frame(frame)
        actions.pack(side="bottom", before=self.status)
        self.open_button = ttk.Button(actions, text=tr("Datei öffnen"),
                                      command=lambda: open_file(self.path) if self.path else None)
        self.open_button.pack(side="left", padx=4)
        ttk.Button(actions, text=tr("Schließen"), command=self.destroy).pack(side="left", padx=4)
        table.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda event: self.destroy())
        self.select(None)

    def select(self, path):
        if path == self.path and path is not None:
            return
        self.path = path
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
                self.results.put((path, rows, warnings, None))
            except Exception as exc:
                self.results.put((path, [], [], str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.timer = self.after(40, self._poll)

    def _poll(self):
        self.timer = None
        try:
            path, rows, warnings, error = self.results.get_nowait()
        except queue.Empty:
            self.timer = self.after(40, self._poll)
            return
        self.running = False
        if path != self.path:
            if self.path:
                self._start()
            return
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
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        super().destroy()
