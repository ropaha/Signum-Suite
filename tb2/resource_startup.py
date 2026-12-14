"""Shared startup resource check, with delayed progress UI."""
import os
import queue
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from tb2.directory_validation import validate_directory
from tb2.i18n import _
from tb2.resource_catalog import catalog_path, load_catalog, refresh_catalog, ResourceRefreshCancelled
from tb2.settings import load_option, save_option
from tb2.directory_management import tbl_root
from tb2.window_position import center_window
from tb2.app_identity import apply_window_icon


def ensure_signum_root():
    """Ask before constructing the application; cancellation leaves settings intact."""
    root = load_option("signum_root", "")
    if tbl_root(root) is not None:
        return True
    parent = tk.Tk()
    parent.withdraw()
    try:
        accepted = tk.BooleanVar(parent, value=False)
        dialog = tk.Toplevel(parent)
        dialog.title(_("Signum – Ersteinrichtung"))
        apply_window_icon(dialog)
        dialog.resizable(False, False)
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=_("Willkommen!"), font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        ttk.Label(body, wraplength=420, justify="left", text=_(
            "Bitte wähle den Stammordner deiner Signum-Installation aus.\n\n"
            "Dieser muss die Unterordner TBL, FNT, STN, ORN und BAU enthalten.\n\n"
            "Anschließend wird der Ressourcenkatalog automatisch erstellt."
        )).pack(anchor="w", pady=12)
        buttons = ttk.Frame(body)
        buttons.pack(fill="x")

        def proceed():
            accepted.set(True)
            dialog.destroy()

        ttk.Button(buttons, text=_("Ordner auswählen …"), command=proceed).pack(side="right")
        ttk.Button(buttons, text=_("Abbrechen"), command=dialog.destroy).pack(side="right", padx=8)
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.update_idletasks()
        center_window(dialog, dialog.winfo_reqwidth(), dialog.winfo_reqheight())
        dialog.grab_set()
        parent.wait_window(dialog)
        if not accepted.get():
            return False
        while True:
            selected = filedialog.askdirectory(parent=parent, title=_("Signum-Ordner …"))
            if not selected:
                return False
            if validate_directory(parent, selected, "signum_root"):
                root = str(Path(selected).resolve())
                return switch_resource_root(parent, root, lambda: save_option("signum_root", root))
    finally:
        parent.destroy()


def startup_resources(parent):
    root = load_option("signum_root", "")
    if not root or not validate_directory(parent, root, "signum_root"):
        return False
    previous = load_catalog()
    usable = previous is not None and not previous["errors"] and previous["resource_root"] == str(Path(root).resolve())
    if not load_option("resource_auto_check", True) and usable:
        return True

    parent.withdraw()
    try:
        if run_resource_refresh(parent, root):
            return True
        if usable:
            messagebox.showwarning(_("Ressourcenkatalog"), _("Der bisherige Ressourcenkatalog wird weiterverwendet."), parent=parent)
        return usable
    finally:
        parent.deiconify()


def switch_resource_root(parent, root, save_settings):
    """Stage a new catalog and restore the old one if settings cannot be saved."""
    try:
        path = catalog_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as folder:
            staged = Path(folder) / "new.json"
            backup = Path(folder) / "old.json"
            if not run_resource_refresh(parent, root, force=True, path=staged):
                return False
            existed = path.exists()
            if existed:
                backup.write_bytes(path.read_bytes())
            os.replace(staged, path)
            try:
                saved = save_settings()
            except Exception:
                saved = False
            if saved:
                return True
            if existed:
                os.replace(backup, path)
            else:
                path.unlink()
            messagebox.showerror(_("Einstellungen"), _("Speichern fehlgeschlagen"), parent=parent)
            return False
    except OSError as exc:
        messagebox.showerror(_("Ressourcenkatalog"), str(exc), parent=parent)
        return False


def run_resource_refresh(parent, root, *, force=False, path=None):
    previous_grab = parent.grab_current()
    results = queue.Queue()
    progress = queue.Queue(maxsize=1)
    stop = threading.Event()
    cancelled = object()
    finished = tk.BooleanVar(parent, value=False)
    dialog = None
    bar = None
    latest = None

    def report(done, total):
        try:
            progress.get_nowait()
        except queue.Empty:
            pass
        progress.put_nowait((done, total))

    def worker():
        try:
            refresh_catalog(root, progress=report, force=force, stop=stop, path=path)
            results.put(None)
        except ResourceRefreshCancelled:
            results.put(cancelled)
        except Exception as exc:
            results.put(str(exc))

    def show_progress():
        nonlocal dialog, bar
        if finished.get():
            return
        dialog = tk.Toplevel(parent)
        dialog.title(_("Ressourcenkatalog"))
        apply_window_icon(dialog)
        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)
        status = ttk.Label(body, text=_("Ressourcendateien werden gesucht …"))
        status.pack(anchor="w")
        bar = ttk.Progressbar(body, length=340, mode="indeterminate")
        bar.pack(fill="x", pady=(12, 0))
        bar.start(15)
        def cancel():
            stop.set()
            button.configure(state="disabled")
            status.configure(text=_("Ressourcenprüfung wird abgebrochen …"))

        button = ttk.Button(body, text=_("Abbrechen"), command=cancel)
        button.pack(anchor="e", pady=(12, 0))
        dialog.protocol("WM_DELETE_WINDOW", cancel)
        dialog.bind("<Escape>", lambda event: cancel())
        dialog.update_idletasks()
        center_window(dialog, max(390, dialog.winfo_reqwidth()), dialog.winfo_reqheight())
        dialog.grab_set()

    def poll():
        nonlocal latest
        try:
            latest = progress.get_nowait()
        except queue.Empty:
            pass
        if bar is not None and latest is not None:
            done, total = latest
            bar.stop()
            bar.configure(mode="determinate", maximum=max(total, 1), value=done)
        try:
            error = results.get_nowait()
        except queue.Empty:
            parent.after(50, poll)
            return
        if dialog is not None:
            bar.stop()
            dialog.destroy()
        if previous_grab is not None:
            previous_grab.grab_set()
        if error is not None and error is not cancelled:
            messagebox.showerror(_("Ressourcenkatalog"), error, parent=parent)
        outcome.append(error is None)
        finished.set(True)

    outcome = []
    threading.Thread(target=worker, daemon=True).start()
    delayed = parent.after(0 if force else 1500, show_progress)
    parent.after(0, poll)
    try:
        parent.wait_variable(finished)
    finally:
        parent.after_cancel(delayed)
    return outcome[0]
