"""V89: exercise the actual Analyzer core, including review candidates."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tb2.analyzer import analyze


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--resource-root", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    details, fingerprints, resources = [], {}, []
    t = perf_counter()
    report = analyze(args.root, progress=lambda i, n: print(f"{i}/{n}", flush=True) if i % 100 == 0 or i == n else None,
                     details=details, fingerprints=fingerprints,
                     resource_root=args.resource_root, resource_details=resources)
    report.update(version="V89", seconds=perf_counter()-t, details=details,
                  fingerprints=fingerprints, resource_details=resources)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report["totals"], report["errors"], report["resource_counts"])
    return int(not report["complete"] or bool(report["resource_errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
