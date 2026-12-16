"""V29: compare ABCD0850 against both V28 object layouts."""
import argparse
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path
from profile_0854 import probe

MAGIC = bytes.fromhex("5008cdab")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), matched=0, errors=0)
    outcomes = {str(delta): Counter() for delta in (0, -6)}
    samples = {str(delta): defaultdict(list) for delta in (0, -6)}
    comparison = Counter()
    for f in files:
        try:
            with f.open("rb") as stream:
                if stream.read(4) != MAGIC:
                    continue
                totals["matched"] += 1
                d = MAGIC + stream.read()
            results = []
            for delta in (0, -6):
                key = str(delta)
                status, row = probe(d, object_delta=delta)
                outcomes[key][status] += 1
                results.append(status == "equal_eof")
                if len(samples[key][status]) < 10:
                    if args.include_paths:
                        row["file"] = str(f)
                    samples[key][status].append(row)
            comparison[{(True, True): "both", (True, False): "only_0", (False, True): "only_minus6", (False, False): "neither"}[tuple(results)]] += 1
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
    report = dict(version="V29", format="ABCD0850", baseline="V28", totals=dict(totals), comparison=dict(comparison), outcomes=outcomes, samples=samples)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["comparison"], report["outcomes"])
    return int(bool(totals["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
