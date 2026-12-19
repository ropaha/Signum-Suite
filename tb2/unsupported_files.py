"""Collect unsupported Signum signatures without reparsing documents."""
from dataclasses import dataclass
from pathlib import Path

from tb2.document_parser import detect_format
from tb2.i18n import _


@dataclass(frozen=True)
class UnsupportedFile:
    path: str
    signature: str
    known_family: bool


def unsupported_file(path, data):
    """Short headers are incomplete, not unknown versions."""
    if len(data) < 4 or detect_format(data) is not None:
        return None
    version = int.from_bytes(data[:4], 'little')
    return UnsupportedFile(str(Path(path).absolute()),
                           f"{version:08X}", version >> 16 == 0xABCD)


def format_report(entries):
    """Stable, grouped UTF-8-ready report with absolute paths."""
    groups = {}
    for entry in entries:
        groups.setdefault((entry.known_family, entry.signature), set()).add(entry.path)
    lines = [_("Nicht unterstützte Dateiversionen"), ""]
    for (known_family, signature), paths in sorted(groups.items(), reverse=True):
        label = _("Dateiversion") if known_family else _("Unbekannter Dateikopf")
        lines.append(f"{label}: {signature}")
        lines.extend(sorted(paths, key=lambda p: (p.casefold(), p)))
        lines.append("")
    lines.append(_("Betroffene Dateien: {count}").format(count=sum(map(len, groups.values()))))
    return "\n".join(lines) + "\n"
