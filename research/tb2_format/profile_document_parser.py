"""V77: structural document parser corpus validation."""
import argparse
import json
from collections import Counter
from pathlib import Path
from document_parser import detect_format, parse_document
from document_model import ParseStatus
from glyph_validity import classify_document
from profile_font_counts import catalog


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    ap.add_argument("--fonts", type=Path)
    ap.add_argument("--format", choices=("FA408904", "ABCD1114", "ABCD0350", "ABCD0500", "ABCD0725", "ABCD0820", "ABCD0830", "ABCD0850", "ABCD0851", "ABCD0853", "ABCD0854"), default="ABCD1114")
    args = ap.parse_args()
    if args.fonts is not None and not args.fonts.is_dir():
        ap.error("--fonts must be a directory")
    resources = catalog(args.fonts) if args.fonts is not None else None
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), modern=0, errors=0, groups=0, lines=0, glyphs=0)
    outcomes, kinds, states = Counter(), Counter(), Counter()
    details = []
    warnings, warning_details = Counter(), []
    validity_outcomes = Counter()
    exceptions = Counter()
    for f in files:
        path = {"file": str(f)} if args.include_paths else {}
        try:
            with f.open("rb") as stream:
                marker = stream.read(4)
                if detect_format(marker) != args.format:
                    continue
                totals["modern" if args.format == "ABCD1114" else "matched"] += 1
                doc = parse_document(marker + stream.read())
            outcomes[doc.status.value] += 1
            if doc.status != ParseStatus.COMPLETE:
                details.append(dict(status=doc.status.value,
                                    diagnostics=[vars(d) for d in doc.diagnostics], **path))
                continue
            for diagnostic in doc.diagnostics:
                warnings[diagnostic.code] += 1
                warning_details.append(dict(diagnostic=vars(diagnostic), expected_glyphs=doc.expected_glyphs,
                                            stored_glyphs=doc.stored_count, **path))
            if resources is not None:
                doc = classify_document(doc, resources[0], resources[2])
                local = Counter(g.state.value for g in doc.glyphs)
                validity_outcomes["unknown_resource" if local["unknown"] else "missing_glyph" if local["missing"] else "resolved"] += 1
                for line in doc.lines:
                    for g in line.glyphs:
                        if g.state.value in ("missing", "unknown", "fallback"):
                            exceptions[f"{g.state.value}:{line.font}:{g.code:02X}"] += 1
            totals.update(groups=len(doc.groups), lines=len(doc.lines), glyphs=doc.stored_count)
            kinds.update(g.kind.value for g in doc.glyphs)
            states.update(g.state.value for g in doc.glyphs)
        except Exception as exc:
            totals["errors"] += 1
            details.append(dict(status="error", error=repr(exc), **path))
    report = dict(version="V77", format=args.format, totals=dict(totals), outcomes=dict(outcomes),
                  kinds=dict(kinds), states=dict(states), details=details,
                  warnings=dict(warnings), warning_details=warning_details,
                  validity_outcomes=dict(validity_outcomes), exceptions=dict(exceptions),
                  font_keys=len(resources[0]) if resources is not None else None,
                  rejected_fonts=resources[1] if resources is not None else [])
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"], report["kinds"])
    return int(bool(totals["errors"] or outcomes["invalid"] or outcomes["unsupported"]))


if __name__ == "__main__":
    raise SystemExit(main())
