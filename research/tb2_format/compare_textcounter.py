"""V82: compare actual production counter with structural counting policies."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.tb2_format.legacy.counter import counter_lines
from tb2.counter import add_font_count
from research.tb2_format.legacy.muster import historical_resource_document
from document_parser import parse_document
from document_model import ParseStatus, GlyphState
from glyph_validity import classify_document
from profile_font_counts import catalog


def production(data):
    resources = historical_resource_document(data)
    lines, warnings = ([], []) if resources is not None else counter_lines(data, "fast")
    counts = Counter()
    for font, codes in lines:
        add_font_count(counts, font, codes)
    return counts, len(lines), bool(warnings or (not lines and resources is None)), warnings


def structural(doc):
    compatible, validated, unknown = Counter(), Counter(), Counter()
    lines = 0
    for line in doc.lines:
        if not line.glyphs:
            continue
        lines += 1
        codes = line.original_codes
        if doc.format_id == "FA408904":
            codes = codes.replace(b" ", b"\xfa")
        add_font_count(compatible, line.font, codes)
        font = line.font.upper()
        validated[font] += sum(g.state in (GlyphState.DIRECT, GlyphState.FALLBACK) for g in line.glyphs)
        unknown[font] += sum(g.state == GlyphState.UNKNOWN for g in line.glyphs)
    return compatible, validated, unknown, lines


def delta(a, b):
    return {k: b.get(k, 0) - a.get(k, 0) for k in sorted(a.keys() | b.keys())
            if b.get(k, 0) != a.get(k, 0)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--fonts", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    if not args.fonts.is_dir():
        ap.error("--fonts must be a directory")
    fonts, rejected, verified = catalog(args.fonts)
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    names = ("production", "compatible", "validated", "unknown")
    totals = {k: Counter() for k in names}
    all_production = Counter()
    stats, outcomes, seconds = Counter(), Counter(), Counter()
    details = []
    for i, f in enumerate(files, 1):
        path = {"file": str(f)} if args.include_paths else {}
        try:
            t = perf_counter()
            raw = f.read_bytes()
            seconds["read"] += perf_counter() - t
            t = perf_counter()
            old, old_lines, uncertain, warnings = production(raw)
            seconds["production"] += perf_counter() - t
            all_production.update(old)
            stats.update(production_files=1, production_lines=old_lines, production_uncertain=int(uncertain))
            t = perf_counter()
            doc = parse_document(raw)
            seconds["structure_parse"] += perf_counter() - t
            if doc.status != ParseStatus.COMPLETE:
                status = "structure_" + doc.status.value
                outcomes[status] += 1
                details.append(dict(outcome=status, format=doc.format_id, production=dict(old),
                                    diagnostics=[vars(d) for d in doc.diagnostics], **path))
                continue
            t = perf_counter()
            classified = classify_document(doc, fonts, verified)
            seconds["classification"] += perf_counter() - t
            t = perf_counter()
            comp, valid, unknown, lines = structural(classified)
            seconds["structure_count"] += perf_counter() - t
            for name, counts in zip(names, (old, comp, valid, unknown)):
                totals[name].update(counts)
            stats.update(compared=1, compared_production_lines=old_lines, structure_lines=lines,
                         structure_empty_lines=len(doc.lines)-lines,
                         structure_diagnostic_files=int(bool(doc.diagnostics)),
                         unknown_files=int(bool(sum(unknown.values()))))
            diff = delta(old, comp)
            change = sum(comp.values()) - sum(old.values())
            status = ("equal" if not diff and old.keys() == comp.keys() else
                      "more" if change > 0 else "fewer" if change < 0 else "same_total_different_fonts")
            outcomes[status] += 1
            if status != "equal" or delta(comp, valid) or uncertain or doc.diagnostics:
                details.append(dict(outcome=status, format=doc.format_id, production=dict(old),
                                    compatible=dict(comp), validated=dict(valid), unknown=dict(unknown),
                                    extraction_delta=diff, validity_delta=delta(comp, valid),
                                    production_lines=old_lines, structure_lines=lines,
                                    production_warnings=warnings, diagnostics=[vars(d) for d in doc.diagnostics], **path))
        except Exception as exc:
            outcomes["error"] += 1
            details.append(dict(outcome="error", error=repr(exc), **path))
        finally:
            if i % 100 == 0 or i == len(files):
                print(f"{i}/{len(files)}", dict(outcomes), flush=True)
    report = dict(version="V82", files=len(files), stats=dict(stats), outcomes=dict(outcomes),
                  totals={k: sum(v.values()) for k,v in totals.items()}, by_font=totals,
                  production_all_files=dict(all_production),
                  extraction_delta=delta(totals["production"], totals["compatible"]),
                  validity_delta=delta(totals["compatible"], totals["validated"]),
                  seconds=dict(seconds), font_keys=len(fonts), rejected_fonts=rejected, details=details)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"], report["seconds"])
    return int(bool(outcomes["error"] or outcomes["structure_invalid"] or outcomes["structure_unsupported"]))


if __name__ == "__main__":
    raise SystemExit(main())
