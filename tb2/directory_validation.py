"""Validation of user-selected Signum directories."""
from pathlib import Path
from tb2.i18n import _

REQUIRED_DIRECTORIES = ("TBL", "FNT", "STN", "ORN", "BAU")


def missing_root_directories(folder):
    try:
        names = {p.name.casefold() for p in Path(folder).iterdir() if p.is_dir()}
    except (OSError, ValueError):
        names = set()
    return tuple(name for name in REQUIRED_DIRECTORIES if name.casefold() not in names)


def is_tbl_directory(folder):
    try:
        path = Path(folder).resolve()
        return path.is_dir() and any(part.casefold() == "tbl" for part in path.parts)
    except (OSError, ValueError, RuntimeError):
        return False


def validate_directory(parent, folder, kind):
    if kind == "signum_root":
        missing = missing_root_directories(folder)
        if not missing:
            return True
        message = _("Ungültiger Signum-Stammordner. Fehlende Unterverzeichnisse: {folders}").format(
            folders=", ".join(missing))
    elif kind == "last_folder":
        from tb2.settings import load_option
        from tb2.directory_management import valid_folder
        root = load_option("signum_root", "")
        if valid_folder(root, folder) is not None:
            return True
        message = _("Bitte einen TBL-Ordner oder einen seiner Unterordner auswählen.")
    else:
        return True
    from tkinter import messagebox
    messagebox.showerror(_("Bitte einen gültigen Ordner auswählen."), message, parent=parent)
    return False
