"""V84: compare Analyzer metrics, review policy and optional resource checks."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tb2.analyzer import warning_code
from research.tb2_format.legacy.counter import counter_lines
from tb2.counter import count_characters
from tb2.metadata import extract_metadata
from tb2.jpeg_fast import jpeg_ranges
from tb2.analyzer_resources import inventory_resources, check_resources
from tb2.resource_validation import ResourceIndex
from document_parser import parse_document
from document_model import ParseStatus


def production(data, spans):
    lines, warnings = counter_lines(data, "fast", spans=spans)
    return dict(characters=count_characters(lines), lines=len(lines),
                without_lines=not lines, with_warnings=bool(warnings),
                review=bool(warnings or not lines),
                codes=sorted({warning_code(w) for w in warnings})), lines, warnings


def structural(doc):
    complete = doc.status == ParseStatus.COMPLETE
    lines = [(line.font, line.original_codes) for line in doc.lines if line.glyphs] if complete else []
    if doc.format_id == "FA408904":
        lines = [(font, codes.replace(b" ", b"\xfa")) for font, codes in lines]
    codes = sorted({d.code for d in doc.diagnostics} |
                   ({doc.status.value} if not complete else set()))
    return dict(characters=count_characters(lines) if complete else None,
                lines=len(lines) if complete else None,
                without_lines=complete and not lines, with_warnings=bool(codes),
                review=bool(codes), codes=codes, status=doc.status.value), lines


def transition(old, new):
    return ("retained" if new["review"] else "resolved") if old["review"] else (
        "new" if new["review"] else "neither")


def accumulate(counter, row):
    counter["files"] += 1
    for key in ("characters", "lines", "without_lines", "with_warnings", "review"):
        if row[key] is not None:
            counter[key] += row[key]
    if row["lines"] is None:
        counter["unreadable"] += 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--resource-root", type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    if args.resource_root is not None and not args.resource_root.is_dir():
        ap.error("--resource-root must be a directory")
    inventory = inventory_resources(args.resource_root) if args.resource_root is not None else None
    index = ResourceIndex(inventory) if inventory is not None else None
    if inventory is not None and index.digest is None:
        raise RuntimeError("Resource inventory rejected by ResourceIndex")
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = {k: Counter() for k in ("production", "structure")}
    formats = defaultdict(lambda: {k: Counter() for k in totals})
    warnings = {k: Counter() for k in totals}
    resource_counts = {k: Counter() for k in totals}
    transitions, seconds = Counter(), Counter()
    details = []
    errors = 0
    for i, f in enumerate(files, 1):
        path = {"file": str(f)} if args.include_paths else {}
        try:
            t = perf_counter()
            data = f.read_bytes()
            seconds["read"] += perf_counter() - t
            t = perf_counter()
            meta = extract_metadata(data)["file_version"] or "unknown"
            spans = jpeg_ranges(data)
            seconds["shared_metadata_jpeg"] += perf_counter() - t
            t = perf_counter()
            old, old_lines, old_warnings = production(data, spans)
            seconds["production"] += perf_counter() - t
            t = perf_counter()
            doc = parse_document(data)
            new, new_lines = structural(doc)
            seconds["structure"] += perf_counter() - t
            resource_diff = None
            if index is not None:
                t = perf_counter()
                a = check_resources(index, inventory, data, [font for font, _ in old_lines], old_warnings, spans=spans)
                seconds["production_resources"] += perf_counter() - t
                t = perf_counter()
                # Retain existing reference scanner; only change font inputs.
                b = check_resources(index, inventory, data, [font for font, _ in new_lines], new["codes"], spans=spans)
                seconds["structure_resources"] += perf_counter() - t
                for name, refs in (("production", a), ("structure", b)):
                    resource_counts[name].update(ref["status"] for ref in refs)
                if sorted(json.dumps(ref, sort_keys=True) for ref in a) != sorted(json.dumps(ref, sort_keys=True) for ref in b):
                    resource_diff = dict(production=a, structure=b)
            status = transition(old, new)
            transitions[status] += 1
            for name, row in (("production", old), ("structure", new)):
                accumulate(totals[name], row)
                accumulate(formats[doc.format_id][name], row)
                warnings[name].update(row["codes"])
            if old["review"] or new["review"] or old["characters"] != new["characters"] or old["lines"] != new["lines"] or resource_diff is not None:
                details.append(dict(format=doc.format_id, production_format=meta,
                                    transition=status, production=old, structure=new,
                                    diagnostics=[vars(d) for d in doc.diagnostics],
                                    resource_difference=resource_diff, **path))
        except Exception as exc:
            errors += 1
            details.append(dict(error=repr(exc), **path))
        finally:
            if i % 100 == 0 or i == len(files):
                print(f"{i}/{len(files)}", dict(transitions), flush=True)
    report = dict(version="V84", files=len(files), errors=errors, totals=totals,
                  by_format=dict(formats), transitions=dict(transitions), warnings=warnings,
                  seconds=dict(seconds), resource_checked=inventory is not None,
                  resource_counts=resource_counts,
                  inventory_schema=inventory['schema'] if inventory is not None else None,
                  inventory_counts={k: len(v) for k,v in inventory['resources'].items()} if inventory is not None else {},
                  indexed_names=len(index.entries) if index is not None else 0,
                  resource_errors=inventory["errors"] if inventory is not None else [],
                  details=details)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["transitions"], report["seconds"])
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
