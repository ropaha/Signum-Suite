"""Open local help in the default browser, with no frozen Markdown dependency."""
from functools import lru_cache
from html import escape
import importlib
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
import webbrowser

from tb2.i18n import _, get_language
from tb2.settings import settings_path
from tb2.version import APP_VERSION

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ("textfinder", "textcounter", "analyzer", "settings", "formats", "suite", "resources")
SETTINGS_SECTIONS = ("general", "directories", "resources", "search", "analyzer")


def resolve_help(bundle, topic, language):
    if topic == "changelog":
        path = Path(bundle) / "CHANGELOG.html"
        if path.is_file():
            return path
        raise FileNotFoundError("CHANGELOG.html")
    if topic not in TOPICS:
        raise ValueError("Unknown help topic")
    language = language.lower().replace("_", "-")
    for code in dict.fromkeys((language, language.split("-")[0], "en", "de")):
        if not code.isascii() or not all(part.isalpha() for part in code.split("-")):
            continue
        path = Path(bundle) / "docs" / f"signum-{topic}-{code}.html"
        if path.is_file():
            return path
    raise FileNotFoundError(f"Help: {topic}")


@lru_cache(maxsize=1)
def help_directory():
    # Separate source checkouts and frozen bundles, even within one version.
    base = settings_path().parent / "help" / APP_VERSION
    if getattr(sys, "frozen", False):
        source = Path(sys._MEIPASS) / "help"
        digest = hashlib.sha256()
        for path in sorted(source.rglob("*")):
            if path.is_file():
                digest.update(path.relative_to(source).as_posix().encode("utf-8") + b"\0")
                digest.update(hashlib.sha256(path.read_bytes()).digest())
        return base / ("frozen-" + digest.hexdigest())
    return base / ("source-" + hashlib.sha256(str(ROOT).encode("utf-8")).hexdigest())


def prepare_help():
    destination = help_directory()
    if getattr(sys, "frozen", False):
        if not (destination / ".complete").is_file():
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
                bundle = Path(staging) / "bundle"
                shutil.copytree(Path(sys._MEIPASS) / "help", bundle)
                (bundle / ".complete").touch()
                try:
                    bundle.rename(destination)
                except OSError:
                    if not (destination / ".complete").is_file():
                        raise
    else:
        # Import only in source mode. PyInstaller does not need the renderer.
        importlib.import_module("tb2.help_render").render_bundle(destination, ROOT)
    return destination


def open_help(parent, topic, section=None):
    try:
        path = resolve_help(prepare_help(), topic, get_language())
        url = path.resolve().as_uri()
        if section in SETTINGS_SECTIONS and topic == "settings":
            url += "#settings-" + section
            # Windows ShellExecute can discard fragments of file URLs.
            redirect = path.with_name(f"{path.stem}-{section}-jump.html")
            target = escape(url, quote=True)
            redirect.write_text(f'<!doctype html><meta charset="utf-8">'
                                f'<meta http-equiv="refresh" content="0;url={target}">'
                                f'<a href="{target}">Help</a>', encoding="utf-8")
            url = redirect.resolve().as_uri()
        if not webbrowser.open(url):
            raise OSError("Browser unavailable")
    except (OSError, ImportError, ValueError) as exc:
        from tkinter import messagebox
        messagebox.showerror(_("Hilfe"), _("Die lokale Hilfe konnte nicht geöffnet werden.") + "\n\n" + str(exc),
                             parent=parent)
    return "break"
