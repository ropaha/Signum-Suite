"""V87: exact document-model comparison, including offsets and diagnostics."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from document_parser import parse_document as reference
from tb2.document_parser import parse_document as packaged


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    if not args.root.is_dir():
        ap.error("Existing root required")
    files = sorted(f for f in args.root.rglob("*") if f.is_file() and f.suffix.lower() in (".tb2", ".tbl"))
    counts, formats, seconds = Counter(), {}, Counter()
    differences = []
    for i, f in enumerate(files, 1):
        try:
            t = perf_counter()
            data = f.read_bytes()
            seconds["read"] += perf_counter()-t
            t = perf_counter()
            a = reference(data)
            seconds["reference"] += perf_counter()-t
            t = perf_counter()
            b = packaged(data)
            seconds["packaged"] += perf_counter()-t
            x, y = asdict(a), asdict(b)
            outcome = "equal" if x == y else "different"
            counts[outcome] += 1
            formats.setdefault(a.format_id, Counter())[outcome] += 1
            if x != y:
                differences.append(dict(file=str(f), fields=[k for k in x if x[k] != y[k]]))
        except Exception as exc:
            counts["error"] += 1
            differences.append(dict(file=str(f), error=repr(exc)))
        if i % 100 == 0 or i == len(files):
            print(f"{i}/{len(files)}", flush=True)
    report = dict(version="V87", files=len(files), counts=counts, formats=formats,
                  seconds=seconds, differences=differences)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(dict(counts))
    return int(bool(counts["different"] or counts["error"] or not files))


if __name__ == "__main__":
    raise SystemExit(main())
