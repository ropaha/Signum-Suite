"""Shared, editable export filename suggestions."""
from datetime import datetime

from tb2.i18n import _


def dated_filename(prefix, extension, *, now=None):
    """Use a local timestamp, independent of the display locale."""
    timestamp = datetime.now() if now is None else now
    return f"{prefix}-{timestamp:%Y-%m-%d-%H-%M}{extension}"


def export_filename(kind, extension, *, now=None):
    prefixes = {
        "hits": _("Trefferliste"),
        "review": _("Prüfbericht"),
        "unsupported": _("Nicht-unterstützte-Dateien"),
        "resources": _("Ressourcenkatalog"),
    }
    return dated_filename(prefixes[kind].replace(" ", "-"), extension, now=now)
