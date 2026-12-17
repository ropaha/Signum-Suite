"""Compare production counter and experimental ABCD1114 parser."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.tb2_format.legacy.counter import counter_lines
from parse_lines import MAGIC, parse_lines

CATEGORIES = ("identical", "more", "less", "different", "no_text")


def is_subsequence(a, b):
    it = iter(b)
    return all(any(x == y for y in it) for x in a)


def classify(old, new):
    if not old and not new:
        return "no_text"
    if old == new:
        return "identical"
    if len(new) > len(old) and is_subsequence(old, new):
        return "more"
    if len(old) > len(new) and is_subsequence(new, old):
        return "less"
    return "different"


def compare(data):
    old, warnings = counter_lines(data, "full")
    new = parse_lines(data)
    a = [c for _, glyphs in old for c in glyphs]
    b = [g["code"] for line in new for g in line["glyphs"]]
    return dict(category=classify(a,b), old_lines=len(old), new_lines=len(new),
                old_glyphs=len(a), new_glyphs=len(b),
                old_nonspace=sum(c != 250 for c in a),
                new_nonspace=sum(c != 250 for c in b),
                old_warnings=len(warnings),
                line_boundaries_equal=[bytes(g) for _,g in old] ==
                    [bytes(g["code"] for g in line["glyphs"]) for line in new],
                fonts_equal=[f.replace("/", "\\").casefold() for f,_ in old] ==
                    [line["font"].replace("/", "\\").casefold() for line in new])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true",
                    help="Include relative paths for local diagnosis (private)")
    args = ap.parse_args()
    start = time.monotonic()
    report = dict(files=0, modern=0, compared=0, errors=0,
                  categories=dict.fromkeys(CATEGORIES,0), totals={},
                  by_category={}, no_structure_lines=0, no_structure_but_old=0,
                  details=[])
    totals = Counter()
    groups = {c:Counter() for c in CATEGORIES}
    for path in sorted(args.root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".tb2",".tbl"}:
            continue
        report["files"] += 1
        try:
            data = path.read_bytes()
            if not data.startswith(MAGIC):
                continue
            report["modern"] += 1
            row = compare(data)
        except Exception as exc:
            report["errors"] += 1
            if args.include_paths:
                report["details"].append(dict(path=str(path.relative_to(args.root)),
                                              error=type(exc).__name__))
            continue
        report["compared"] += 1
        category = row["category"]
        report["categories"][category] += 1
        numeric = {k:v for k,v in row.items() if isinstance(v,int)}
        totals.update(numeric)
        groups[category].update(numeric)
        if not row["new_lines"]:
            report["no_structure_lines"] += 1
            report["no_structure_but_old"] += bool(row["old_glyphs"])
        if args.include_paths and (category != "identical" or
                not row["line_boundaries_equal"] or not row["fonts_equal"]):
            report["details"].append(dict(path=str(path.relative_to(args.root)), **row))
    report["totals"] = dict(totals)
    report["by_category"] = {k:dict(v) for k,v in groups.items()}
    report["seconds"] = round(time.monotonic()-start,2)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k != "details"},indent=2))


if __name__ == "__main__":
    main()
