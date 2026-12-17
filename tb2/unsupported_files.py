"""Collect unsupported Signum signatures without reparsing documents."""
from dataclasses import dataclass
from pathlib import Path

from tb2.document_parser import detect_format


@dataclass(frozen=True)
class UnsupportedFile:
    path: str
    signature: str


def unsupported_file(path, data):
    """Short headers are incomplete, not unknown versions."""
    if len(data) < 4 or detect_format(data) is not None:
        return None
    return UnsupportedFile(str(Path(path).absolute()),
                           f"{int.from_bytes(data[:4], 'little'):08X}")


def format_report(entries):
    """Stable, grouped UTF-8-ready report with absolute paths."""
    groups = {}
    for entry in entries:
        groups.setdefault(entry.signature, set()).add(entry.path)
    lines = ["Signum - unsupported file signatures", ""]
    for signature, paths in sorted(groups.items()):
        lines.append(signature)
        lines.extend(sorted(paths, key=lambda p: (p.casefold(), p)))
        lines.append("")
    lines.append(f"Files: {sum(map(len, groups.values()))}")
    return "\n".join(lines) + "\n"
