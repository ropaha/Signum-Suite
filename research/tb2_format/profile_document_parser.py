"""V69: structural document parser corpus validation."""
import argparse
import json
from collections import Counter
from pathlib import Path
from document_parser import detect_format, parse_document
from document_model import ParseStatus


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), modern=0, errors=0, groups=0, lines=0, glyphs=0)
    outcomes, kinds, states = Counter(), Counter(), Counter()
    details = []
    for f in files:
        path = {"file": str(f)} if args.include_paths else {}
        try:
            with f.open("rb") as stream:
                marker = stream.read(4)
                if detect_format(marker) != "ABCD1114":
                    continue
                totals["modern"] += 1
                doc = parse_document(marker + stream.read())
            outcomes[doc.status.value] += 1
            if doc.status != ParseStatus.COMPLETE:
                details.append(dict(status=doc.status.value,
                                    diagnostics=[vars(d) for d in doc.diagnostics], **path))
                continue
            totals.update(groups=len(doc.groups), lines=len(doc.lines), glyphs=doc.stored_count)
            kinds.update(g.kind.value for g in doc.glyphs)
            states.update(g.state.value for g in doc.glyphs)
        except Exception as exc:
            totals["errors"] += 1
            details.append(dict(status="error", error=repr(exc), **path))
    report = dict(version="V69", totals=dict(totals), outcomes=dict(outcomes),
                  kinds=dict(kinds), states=dict(states), details=details)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"], report["kinds"])
    return int(bool(totals["errors"] or outcomes["invalid"] or outcomes["unsupported"]))


if __name__ == "__main__":
    raise SystemExit(main())
