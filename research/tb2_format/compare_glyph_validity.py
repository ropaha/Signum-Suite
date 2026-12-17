"""V81: isolate extraction differences using a shared glyph classifier."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.tb2_format.legacy.muster import extract_counter_lines
from document_parser import parse_document
from document_model import ParseStatus, GlyphState
from glyph_validity import classify_code
from profile_font_counts import catalog


def summarize(lines, fmt, fonts, verified):
    result = Counter()
    by_font = defaultdict(Counter)
    exceptions = Counter()
    for font, codes in lines:
        for code in codes:
            state, resolved = ((GlyphState.SPACE, None)
                               if fmt == "FA408904" and code == 0x20
                               else classify_code(font, code, fonts, verified))
            result[state.value] += 1
            by_font[font][state.value] += 1
            if state in (GlyphState.MISSING, GlyphState.UNKNOWN, GlyphState.FALLBACK):
                exceptions[f"{state.value}:{font}:{code:02X}"] += 1
    return dict(result), {k: dict(v) for k, v in by_font.items()}, dict(exceptions)


def outcome(old, new):
    if old == new:
        return "equal"
    a, b = old[0], new[0]
    av = a.get("direct", 0) + a.get("fallback", 0)
    bv = b.get("direct", 0) + b.get("fallback", 0)
    if bv > av:
        return "more_valid"
    if bv < av:
        return "fewer_valid"
    return "same_valid_different_details"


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
    totals = {"pattern": Counter(), "structure": Counter()}
    formats = defaultdict(lambda: {"pattern": Counter(), "structure": Counter()})
    outcomes = Counter()
    details = []
    seconds = Counter()
    for i, f in enumerate(files, 1):
        path = {"file": str(f)} if args.include_paths else {}
        try:
            raw = f.read_bytes()
            t = perf_counter()
            doc = parse_document(raw)
            seconds["structure_parse"] += perf_counter() - t
            fmt = doc.format_id
            if doc.status != ParseStatus.COMPLETE:
                status = "structure_" + doc.status.value
                outcomes[status] += 1
                details.append(dict(outcome=status, format=fmt,
                                    diagnostics=[vars(d) for d in doc.diagnostics], **path))
                continue
            t = perf_counter()
            old_lines, warnings = extract_counter_lines(raw)
            seconds["pattern_parse"] += perf_counter() - t
            t = perf_counter()
            old = summarize(old_lines, fmt, fonts, verified)
            seconds["pattern_validity"] += perf_counter() - t
            t = perf_counter()
            new = summarize(((line.font, line.original_codes) for line in doc.lines),
                            fmt, fonts, verified)
            seconds["structure_validity"] += perf_counter() - t
            status = outcome(old, new)
            outcomes[status] += 1
            for name, result in (("pattern", old), ("structure", new)):
                totals[name].update(result[0])
                formats[fmt][name].update(result[0])
            if status != "equal" or warnings or doc.diagnostics:
                def describe(result):
                    return dict(states=result[0], fonts=result[1], exceptions=result[2])
                details.append(dict(outcome=status, format=fmt, pattern=describe(old),
                                    structure=describe(new), pattern_warnings=warnings,
                                    diagnostics=[vars(d) for d in doc.diagnostics], **path))
        except Exception as exc:
            outcomes["error"] += 1
            details.append(dict(outcome="error", error=repr(exc), **path))
        finally:
            if i % 100 == 0 or i == len(files):
                print(f"{i}/{len(files)}", dict(outcomes), flush=True)
    report = dict(version="V81", files=len(files), outcomes=dict(outcomes),
                  totals=totals, by_format=dict(formats), seconds=dict(seconds),
                  font_keys=len(fonts), rejected_fonts=rejected, details=details)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"], report["seconds"])
    return int(bool(outcomes["error"] or outcomes["structure_invalid"] or outcomes["structure_unsupported"]))


if __name__ == "__main__":
    raise SystemExit(main())
