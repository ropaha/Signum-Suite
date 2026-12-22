"""Immutable search snapshots and localized text report."""
from dataclasses import dataclass
from datetime import datetime

from tb2.i18n import _
from tb2.formatting import format_number


@dataclass(frozen=True)
class SearchParameters:
    started: datetime
    version: str
    term: str
    folder: str
    recursive: bool
    case_sensitive: bool
    whole_word: bool


@dataclass(frozen=True)
class SearchReport:
    parameters: SearchParameters
    total: int
    processed: int
    issues: int
    seconds: float
    cancelled: bool
    paths: tuple[str, ...]


def format_report(report):
    p = report.parameters
    def yes_no(value):
        return _("Ja") if value else _("Nein")
    fields = [
        (_("Zeitpunkt der Suche"), p.started.isoformat(sep=" ", timespec="seconds")),
        (_("Programmversion"), p.version),
        (_("Gesuchter Text:"), p.term),
        (_("Ordner:"), p.folder),
        (_("Unterordner einbeziehen"), yes_no(p.recursive)),
        (_("Groß-/Kleinschreibung beachten"), yes_no(p.case_sensitive)),
        (_("Nur ganze Wörter"), yes_no(p.whole_word)),
        (_("Status"), _("Abgebrochen") if report.cancelled else _("Suche abgeschlossen.")),
        (_("Gefundene Dateien"), format_number(report.total)),
        (_("Geprüfte Dateien"), format_number(report.processed)),
        (_("Treffer"), format_number(len(report.paths))),
        (_("Zugriffsprobleme"), format_number(report.issues)),
        (_("Suchdauer (s)"), format_number(report.seconds, 2)),
    ]
    lines = [_("Signum Textfinder – Trefferliste"), "=" * 48, ""]
    lines.extend(f"{label.rstrip(':')}: {value}" for label, value in fields)
    lines.extend(["", "=" * 48, _("Trefferpfade"), "=" * 48, *report.paths])
    return "\n".join(lines) + "\n"
