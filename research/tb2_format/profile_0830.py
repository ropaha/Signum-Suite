"""V31: compare ABCD0830 against three known V30 object layouts."""
import argparse
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path
from profile_0854 import probe, TAIL

MAGIC = bytes.fromhex("3008cdab")
LAYOUTS = {"0854": (0, TAIL), "0851": (-6, TAIL), "0850": (-6, TAIL[:4])}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), matched=0, errors=0)
    outcomes = {key: Counter() for key in LAYOUTS}
    samples = {key: defaultdict(list) for key in LAYOUTS}
    comparison = Counter()
    errors = []
    for f in files:
        try:
            with f.open("rb") as stream:
                if stream.read(4) != MAGIC:
                    continue
                totals["matched"] += 1
                d = MAGIC + stream.read()
            successful = []
            for key, (delta, tail) in LAYOUTS.items():
                status, row = probe(d, object_delta=delta, tail=tail)
                outcomes[key][status] += 1
                if status == "equal_eof":
                    successful.append(key)
                if len(samples[key][status]) < 10:
                    if args.include_paths:
                        row["file"] = str(f)
                    samples[key][status].append(row)
            comparison["+".join(successful) if successful else "none"] += 1
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
            if len(errors) < 10:
                row = {"error": str(exc)}
                if args.include_paths:
                    row["file"] = str(f)
                errors.append(row)
    report = dict(version="V31", format="ABCD0830", baseline="V30", totals=dict(totals), comparison=dict(comparison), outcomes=outcomes, samples=samples, error_samples=errors)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["comparison"], report["outcomes"])
    return int(bool(totals["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
