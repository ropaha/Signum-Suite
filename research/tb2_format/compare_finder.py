"""V86: compare production Finder with CP850 structural line search."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.tb2_format.legacy.jpeg_search import search_data
from tb2.jpeg_fast import jpeg_ranges
from tb2.resource_paths import mask_resource_paths
from tb2.word_boundaries import is_word_char
from document_parser import parse_document
from document_model import ParseStatus


def pattern(term, case_sensitive, whole_word):
    left = r"(?<!\w)" if whole_word and is_word_char(term[0]) else ""
    right = r"(?!\w)" if whole_word and is_word_char(term[-1]) else ""
    return re.compile(left + re.escape(term) + right, 0 if case_sensitive else re.IGNORECASE)


def texts(doc):
    return [(line.font, line.original_codes.replace(b"\xfa", b" ").decode("cp850"))
            for line in doc.lines if line.glyphs]


def matches(lines, regex):
    return [(font, value) for font, value in lines if regex.search(value)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--term", action="append", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--case-sensitive", action="store_true")
    ap.add_argument("--both-cases", action="store_true")
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    if not args.root.is_dir() or any(not t.strip() for t in args.term):
        ap.error("Existing root and nonempty terms required")
    queries = [(term, case, whole, pattern(term, case, whole))
               for term in dict.fromkeys(args.term)
               for case in ((False, True) if args.both_cases else (args.case_sensitive,))
               for whole in (False, True)]
    results = [dict(term=term, case_sensitive=case, whole_word=whole, counts=Counter(), differences=[],
                    production_seconds=0., structure_search_seconds=0.) for term, case, whole, _ in queries]
    files = sorted(f for f in args.root.rglob("*") if f.is_file() and f.suffix.lower() in (".tb2", ".tbl"))
    seconds, statuses = Counter(), Counter()
    errors = []
    for i, f in enumerate(files, 1):
        path = {"file": str(f)} if args.include_paths else {}
        try:
            t = perf_counter()
            raw = f.read_bytes()
            seconds["read"] += perf_counter()-t
            t = perf_counter()
            doc = parse_document(raw)
            lines = texts(doc) if doc.status == ParseStatus.COMPLETE else []
            seconds["structure_prepare"] += perf_counter()-t
            statuses[doc.status.value] += 1
            t = perf_counter()
            data = mask_resource_paths(raw)
            spans = jpeg_ranges(data)
            seconds["production_prepare"] += perf_counter()-t
            for (term, case, whole, regex), result in zip(queries, results):
                t = perf_counter()
                old = search_data(data, term, case, whole, spans=spans)
                result["production_seconds"] += perf_counter()-t
                t = perf_counter()
                hits = matches(lines, regex)
                result["structure_search_seconds"] += perf_counter()-t
                new = bool(hits)
                counts = result["counts"]
                counts["production_hits"] += old
                if doc.status != ParseStatus.COMPLETE:
                    counts["structure_unreadable"] += 1
                    if old:
                        counts["production_hit_unreadable"] += 1
                        result["differences"].append(dict(outcome="unreadable", format=doc.format_id, **path))
                    continue
                counts["structure_hits"] += new
                outcome = "both" if old and new else "production_only" if old else "structure_only" if new else "neither"
                counts[outcome] += 1
                if old != new:
                    result["differences"].append(dict(outcome=outcome, format=doc.format_id,
                                                       matching_lines=hits, lines=lines, **path))
        except Exception as exc:
            errors.append(dict(error=repr(exc), **path))
        finally:
            if i % 100 == 0 or i == len(files):
                print(f"{i}/{len(files)}", flush=True)
    report = dict(version="V86", files=len(files), case_sensitive=None if args.both_cases else args.case_sensitive,
                  statuses=statuses, seconds=seconds, errors=errors, queries=results)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for result in results:
        print(result["term"], result["case_sensitive"], result["whole_word"], dict(result["counts"]))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
