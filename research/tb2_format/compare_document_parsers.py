"""V79: compare raw pattern extraction and structural parsing per file."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.tb2_format.legacy.muster import extract_counter_lines
from document_parser import detect_format, parse_document
from document_model import ParseStatus


def compare_lines(old, new):
    old_codes = [codes for _, codes in old]
    new_codes = [codes for _, codes in new]
    if old == new:
        return "equal"
    if old_codes == new_codes:
        return "font_only"
    if b"".join(old_codes) == b"".join(new_codes):
        return "line_boundaries"
    if not old:
        return "pattern_empty"
    if not new:
        return "structure_empty"
    return "text_difference"


def describe(lines):
    return [dict(font=font, codes_hex=codes.hex(), count=len(codes),
                 text=codes.decode("cp850", errors="replace")) for font, codes in lines]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), errors=0)
    outcomes = Counter()
    by_format = defaultdict(Counter)
    details = []
    timings = dict(pattern=0.0, structure=0.0)
    for i, f in enumerate(files, 1):
        path = {"file": str(f)} if args.include_paths else {}
        fmt = "UNKNOWN"
        try:
            raw = f.read_bytes()
            fmt = detect_format(raw) or "UNKNOWN"
            # Alternate execution order to reduce systematic warm-up bias.
            def pattern():
                t = perf_counter()
                try:
                    return extract_counter_lines(raw)
                finally:
                    timings["pattern"] += perf_counter()-t
            def structure():
                t = perf_counter()
                try:
                    return parse_document(raw)
                finally:
                    timings["structure"] += perf_counter()-t
            if i % 2:
                old, warnings = pattern()
                doc = structure()
            else:
                doc = structure()
                old, warnings = pattern()
            old = list(old)
            new = [(line.font, line.original_codes) for line in doc.lines]
            result = compare_lines(old, new) if doc.status == ParseStatus.COMPLETE else "structure_" + doc.status.value
            outcomes[result] += 1
            by_format[fmt][result] += 1
            totals.update(compared=1, pattern_lines=len(old), structure_lines=len(new),
                          pattern_glyphs=sum(len(c) for _, c in old), structure_glyphs=doc.stored_count,
                          pattern_warning_files=int(bool(warnings)), structure_diagnostic_files=int(bool(doc.diagnostics)))
            if result != "equal" or warnings or doc.diagnostics:
                details.append(dict(format=fmt, outcome=result, structure_status=doc.status.value,
                                    pattern=describe(old), structure=describe(new),
                                    pattern_warnings=warnings, structure_diagnostics=[vars(d) for d in doc.diagnostics], **path))
        except Exception as exc:
            totals["errors"] += 1
            outcomes["error"] += 1
            by_format[fmt]["error"] += 1
            details.append(dict(format=fmt, outcome="error", error=repr(exc), **path))
        if i % 100 == 0 or i == len(files):
            print(f"{i}/{len(files)}", dict(outcomes), flush=True)
    report = dict(version="V79", totals=dict(totals), outcomes=dict(outcomes),
                  by_format={k: dict(v) for k, v in sorted(by_format.items())},
                  seconds=timings, details=details)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=True), encoding="utf-8")
    print(report["totals"], report["outcomes"], report["seconds"])
    return int(bool(totals["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
