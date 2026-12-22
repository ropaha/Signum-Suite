"""V88: compare the actual Textcounter adapter against V82 compatible counts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tb2.counter import structural_counter_lines, add_font_count
from document_parser import parse_document
from document_model import ParseStatus


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    if not args.root.is_dir():
        ap.error("Existing root required")
    files = sorted(f for f in args.root.rglob("*") if f.is_file() and f.suffix.lower() in (".tb2", ".tbl"))
    outcomes, totals, fonts, seconds = Counter(), Counter(), Counter(), Counter()
    details = []
    for i, f in enumerate(files, 1):
        try:
            t = perf_counter()
            data = f.read_bytes()
            seconds["read"] += perf_counter()-t
            t = perf_counter()
            lines, warnings = structural_counter_lines(data)
            counts = Counter()
            for font, codes in lines:
                add_font_count(counts, font, codes)
            seconds["counter"] += perf_counter()-t
            doc = parse_document(data)
            expected = []
            if doc.status == ParseStatus.COMPLETE:
                for line in doc.lines:
                    if line.glyphs:
                        codes = line.original_codes
                        if doc.format_id == "FA408904":
                            codes = codes.replace(b" ", b"\xfa")
                        expected.append((line.font, codes))
            uncertain = doc.status != ParseStatus.COMPLETE or bool(doc.diagnostics)
            equal = lines == expected and bool(warnings) == uncertain
            outcomes["equal" if equal else "different"] += 1
            totals.update(lines=len(lines), characters=sum(counts.values()), uncertain=int(bool(warnings)),
                          without_lines=int(not lines and not warnings))
            fonts.update(counts)
            if not equal or warnings:
                details.append(dict(file=str(f), equal=equal, status=doc.status.value, warnings=warnings))
        except Exception as exc:
            outcomes["error"] += 1
            details.append(dict(file=str(f), error=repr(exc)))
        if i % 100 == 0 or i == len(files):
            print(f"{i}/{len(files)}", flush=True)
    report = dict(version="V88", files=len(files), outcomes=outcomes, totals=totals,
                  by_font=fonts, seconds=seconds, details=details)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(dict(outcomes), dict(totals))
    return int(bool(outcomes["different"] or outcomes["error"] or not files))


if __name__ == "__main__":
    raise SystemExit(main())
