"""V38: probe ABCD0725 with short header and fixed 587-byte glyphs."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import struct
from profile_0854 import probe
from profile_0830 import object_0830

MAGIC = bytes.fromhex("2507cdab")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), matched=0, errors=0)
    outcomes = Counter()
    samples = defaultdict(list)
    for f in files:
        try:
            with f.open("rb") as stream:
                if stream.read(4) != MAGIC:
                    continue
                totals["matched"] += 1
                d = MAGIC + stream.read()
            status, row = probe(d, object_reader=object_0830, header_size=36, glyph_size=587, glyph_total_offset=32)
            outcomes[status] += 1
            if len(samples[status]) < 10:
                if args.include_paths:
                    row["file"] = str(f)
                samples[status].append(row)
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
            if len(samples["error"]) < 10:
                samples["error"].append(dict(error=str(exc)))
    report = dict(version="V38", format="ABCD0725", baseline="ABCD0830 V35", totals=dict(totals), outcomes=dict(outcomes), samples=dict(samples))
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"])
    return int(bool(totals["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
