"""Shared non-modal dialog for unsupported Signum file signatures."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from tb2.i18n import _
from tb2.export_names import export_filename
from tb2.settings import load_export_folder, remember_export_folder
from tb2.unsupported_files import format_report
from tb2.window_position import center_window


def save_report(parent, report):
    path = filedialog.asksaveasfilename(
        parent=parent, title=_("Liste speichern …"),
        initialdir=load_export_folder() or None,
        initialfile=export_filename("unsupported", ".txt"),
        defaultextension=".txt", filetypes=[("TXT", "*.txt")])
    if not path:
        return False
    try:
        target = Path(path)
        target.write_text(report, encoding="utf-8")
        remember_export_folder(str(target.parent))
    except OSError as exc:
        messagebox.showerror(_("Liste speichern …"), str(exc), parent=parent)
        return False
    return True


def show_unsupported_files(parent, entries):
    entries = tuple(entries)
    if not entries:
        return None
    report = format_report(entries)
    dialog = tk.Toplevel(parent)
    dialog.title(_("Nicht unterstützte Dateiversionen"))
    dialog.transient(parent)
    center_window(dialog, 800, 500, parent=parent)
    dialog.minsize(480, 300)
    body = ttk.Frame(dialog, padding=14)
    body.pack(fill="both", expand=True)
    body.columnconfigure(0, weight=1)
    body.rowconfigure(1, weight=1)
    ttk.Label(body, text=_("Dateien mit unbekannter Dateiversion oder unbekanntem Dateikopf konnten nicht verarbeitet werden."),
              wraplength=440).grid(row=0, column=0, sticky="ew", pady=(0, 10))
    frame = ttk.Frame(body)
    frame.grid(row=1, column=0, sticky="nsew")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    details = tk.Text(frame, wrap="none", padx=8, pady=8)
    details.grid(row=0, column=0, sticky="nsew")
    vertical = ttk.Scrollbar(frame, orient="vertical", command=details.yview)
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=details.xview)
    horizontal.grid(row=1, column=0, sticky="ew")
    details.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    details.insert("1.0", report)
    details.configure(state="disabled")
    footer = ttk.Frame(body)
    footer.grid(row=2, column=0, sticky="ew", pady=(10, 0))
    ttk.Button(footer, text=_("Liste speichern …"),
               command=lambda: save_report(dialog, report)).pack(side="left")
    ttk.Button(footer, text=_("Schließen"), command=dialog.destroy).pack(side="right")
    dialog.bind("<Escape>", lambda event: dialog.destroy())
    return dialog
