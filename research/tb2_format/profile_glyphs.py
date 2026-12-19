"""Profile candidate glyph runs by version and JPEG location."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tb2.jpeg_fast import jpeg_ranges
from tb2.metadata import extract_metadata

TRAILER = re.compile(b"\\x81\\x00\\x00")
KNOWN = {0x7E, 0x80, 0x81, 0x82}


def inspect(data, spans):
    positions = {m.start() - 7 for m in TRAILER.finditer(data) if m.start() >= 7}
    groups = defaultdict(Counter)
    span_index = 0
    outside = set()
    for pos in sorted(positions):
        while span_index < len(spans) and spans[span_index][1] <= pos:
            span_index += 1
        if span_index < len(spans) and spans[span_index][0] < pos + 10:
            groups["jpeg_candidates"][f"{data[pos + 1]:02X}"] += 1
        else:
            outside.add(pos)
    for pos in sorted(outside):
        if pos - 106 in outside:
            continue
        run = []
        while pos in outside:
            run.append(pos)
            pos += 106
        if len(run) < 3:
            continue
        markers = {data[p + 1] for p in run}
        for p in run:
            marker = data[p + 1]
            key = f"{marker:02X}"
            groups["markers"][key] += 1
            if len(markers) == 1:
                groups["uniform_markers"][key] += 1
            if marker not in KNOWN:
                groups["unknown_run_lengths"][f"{key}:{len(run)}"] += 1
                groups["unknown_character_classes"][f"{key}:" + (
                    "zero" if data[p] == 0 else "printable_or_space"
                    if 32 <= data[p] <= 126 or data[p] == 250 else "other")] += 1
                for delta in range(-12, 13):
                    q = p + delta
                    if 0 <= q < len(data) and data[q] in KNOWN:
                        groups["nearby_known_markers"][f"{key}:{delta:+d}"] += 1
        groups["run_lengths"][str(len(run))] += 1
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--recursive", action="store_true")
    args = parser.parse_args()
    paths = (args.path.rglob("*") if args.recursive else args.path.iterdir()) if args.path.is_dir() else [args.path]
    versions = defaultdict(lambda: defaultdict(Counter))
    totals = defaultdict(Counter)
    scanned = errors = 0
    for path in paths:
        if path.suffix.lower() not in (".tb2", ".tbl") or not path.is_file():
            continue
        try:
            data = path.read_bytes()
            version = extract_metadata(data)["file_version"] or "unknown"
            result = inspect(data, jpeg_ranges(data))
            versions[version]["files"]["count"] += 1
            for group, counts in result.items():
                totals[group].update(counts)
                versions[version][group].update(counts)
            scanned += 1
            if scanned % 500 == 0:
                print(f"{scanned} files", file=sys.stderr)
        except OSError:
            errors += 1
    print(json.dumps(dict(scanned=scanned, errors=errors, totals=totals, versions=versions), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
