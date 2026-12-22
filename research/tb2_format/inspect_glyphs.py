"""Count candidate 106-byte glyph runs, without extracting personal text."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

TRAILER = re.compile(b"\\x81\\x00\\x00")


def inspect(data):
    positions = {m.start() - 7 for m in TRAILER.finditer(data) if m.start() >= 7}
    counts = Counter()
    for pos in positions:
        if pos - 106 in positions:
            continue
        run = []
        while pos in positions:
            run.append(data[pos + 1])
            pos += 106
        if len(run) >= 3:
            counts.update(f"0x{marker:02X}" for marker in run)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--recursive", action="store_true")
    args = parser.parse_args()
    paths = (args.path.rglob("*") if args.recursive else args.path.iterdir()) if args.path.is_dir() else [args.path]
    counts = Counter()
    scanned = errors = 0
    for path in paths:
        if path.suffix.lower() not in (".tb2", ".tbl") or not path.is_file():
            continue
        try:
            counts.update(inspect(path.read_bytes()))
            scanned += 1
        except OSError:
            errors += 1
    print(json.dumps(dict(scanned=scanned, errors=errors, candidate_markers=dict(sorted(counts.items()))), indent=2))


if __name__ == "__main__":
    main()
