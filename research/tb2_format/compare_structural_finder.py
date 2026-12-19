"""V90: compare production structural search with V86 on all query variants."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tb2.document_parser import parse_document
from tb2.structural_search import compile_query, search_document
from compare_finder import pattern, texts, matches
from document_parser import parse_document as reference
from document_model import ParseStatus


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--term", action="append", required=True)
    args = ap.parse_args()
    if not args.root.is_dir() or any(not t.strip() for t in args.term):
        ap.error("Existing root and nonempty terms required")
    queries = [(term, case, whole, compile_query(term, case, whole), pattern(term, case, whole))
               for term in dict.fromkeys(args.term) for case in (False, True) for whole in (False, True)]
    results = [dict(term=t, case_sensitive=c, whole_word=w, counts=Counter(), differences=[])
               for t,c,w,_,_ in queries]
    files = sorted(f for f in args.root.rglob("*") if f.is_file() and f.suffix.lower() in (".tb2", ".tbl"))
    seconds, errors = Counter(), []
    for i, f in enumerate(files, 1):
        try:
            t = perf_counter()
            data = f.read_bytes()
            seconds["read"] += perf_counter()-t
            t = perf_counter()
            doc = parse_document(data)
            seconds["parse"] += perf_counter()-t
            old = reference(data)
            lines = texts(old) if old.status == ParseStatus.COMPLETE else []
            for (_,_,_,regex,ref_regex), result in zip(queries, results):
                t = perf_counter()
                hit = search_document(doc, regex)
                seconds["search"] += perf_counter()-t
                expected = bool(matches(lines, ref_regex)) if old.status == ParseStatus.COMPLETE else None
                counts = result["counts"]
                counts["unreadable" if hit is None else "hits" if hit else "misses"] += 1
                counts["equal" if hit == expected else "different"] += 1
                if hit != expected:
                    result["differences"].append(dict(file=str(f), actual=hit, expected=expected))
        except Exception as exc:
            errors.append(dict(file=str(f), error=repr(exc)))
        if i % 100 == 0 or i == len(files):
            print(f"{i}/{len(files)}", flush=True)
    report = dict(version="V90", files=len(files), seconds=seconds, errors=errors, queries=results)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for result in results:
        print(result["term"], result["case_sensitive"], result["whole_word"], dict(result["counts"]))
    return int(bool(errors or not files or any(r["differences"] for r in results)))


if __name__ == "__main__":
    raise SystemExit(main())
