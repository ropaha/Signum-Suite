"""Find representative local files for suspicious 106-byte runs."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tb2.jpeg_fast import jpeg_ranges
from research.tb2_format.legacy.jpeg_search import _plain_segments
from tb2.metadata import extract_metadata
from research.tb2_format.legacy.glyphs import WHOLE_WORD_PROFILES

TARGETS = {0x00, 0x7D, 0x7F, 0x84, 0x7E}
TRAILER = re.compile(b"\\x81\\x00\\x00")


def inspect(data):
    positions = {m.start()-7 for m in TRAILER.finditer(data) if m.start() >= 7}
    for p in sorted(positions):
        if p-106 in positions:
            continue
        run = []
        while p in positions:
            run.append(p)
            p += 106
        if len(run) < 3:
            continue
        for p in run:
            marker = data[p+1]
            if marker not in TARGETS:
                continue
            plausible = 32 <= data[p] <= 126 or data[p] == 250
            matches = set()
            for stride, validator in WHOLE_WORD_PROFILES:
                for shift in range(-24, 25):
                    q = p+shift
                    if q-stride >= 0 and all(validator(data, q+i*stride) for i in (-1,0,1)):
                        matches.add(f"{stride}:{shift:+d}")
            yield marker, plausible, len(run), matches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--examples", type=int, default=5)
    args = parser.parse_args()
    totals = defaultdict(Counter)
    examples = defaultdict(list)
    scanned = errors = 0
    for path in args.root.rglob("*"):
        if path.suffix.lower() not in (".tb2", ".tbl") or not path.is_file():
            continue
        try:
            data = path.read_bytes()
        except OSError:
            errors += 1
            continue
        scanned += 1
        if extract_metadata(data)["file_version"] != "ABCD1114":
            continue
        local = Counter()
        for part in _plain_segments(data, jpeg_ranges(data)):
            for marker, plausible, length, matches in inspect(part):
                key = f"{marker:02X}"
                totals[key]["candidates"] += 1
                totals[key]["plausible"] += plausible
                for match in matches:
                    totals[key]["profile:"+match] += 1
                if plausible and length >= 3 and "106:+0" not in matches:
                    local[key] += 1
        for key, count in local.items():
            examples[key].append((count, str(path.relative_to(args.root))))
            examples[key] = sorted(examples[key], reverse=True)[:max(0,args.examples)]
    print(json.dumps(dict(scanned=scanned, errors=errors, totals=totals, examples=examples), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
