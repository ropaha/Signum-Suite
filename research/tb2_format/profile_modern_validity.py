"""V65: compare ABCD1114 glyphs with the historical FN3 resource model."""
import argparse
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path
from parse_lines import MAGIC
from profile_counted_objects import counted_objects
from profile_counted_groups import counted_groups
from profile_font_counts import (catalog, key, UMLAUT_UPPER, GLYPH_FALLBACKS,
    GROTESK2_FALLBACK, GROTESK2_INVALID)


def classify(font, code, fonts, verified):
    if code == 0xfa:
        return "space"
    k = key(font)
    variants = fonts.get(k, [])
    upper = code - 32 if 0x61 <= code <= 0x7a else UMLAUT_UPPER.get(code, code)
    replacement = GLYPH_FALLBACKS.get(k, {}).get(code, code)
    if k in verified:
        replacement = GROTESK2_FALLBACK.get(code, code)
        if code in GROTESK2_INVALID:
            upper = replacement = code
    present = {code in v or upper in v or replacement in v for v in variants}
    if len(present) != 1:
        return "unknown"
    if not next(iter(present)):
        return "missing"
    if all(code not in v for v in variants):
        return "fallback"
    return "valid"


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
    totals = Counter(files=len(files), modern=0, errors=0, groups=0, lines=0, glyphs=0)
    outcomes = Counter()
    by_kind = defaultdict(Counter)
    geometry = defaultdict(Counter)
    exceptions = defaultdict(Counter)
    details = []
    for f in files:
        path = {"file": str(f)} if args.include_paths else {}
        try:
            with f.open("rb") as stream:
                marker = stream.read(4)
                if marker != MAGIC:
                    continue
                d = marker + stream.read()
            totals["modern"] += 1
            h, objects, p, status = counted_objects(d)
            if status != "complete":
                outcomes["object_" + status] += 1
                details.append(dict(status="object_" + status, **path))
                continue
            count, groups, end, status = counted_groups(d, p)
            if status != "complete":
                outcomes[status] += 1
                details.append(dict(status=status, **path))
                continue
            local = Counter()
            samples = []
            totals["groups"] += len(groups)
            for group in groups:
                for line in group["lines"]:
                    totals["lines"] += 1
                    font = line["font"]
                    for g in line["glyphs"]:
                        code = g["code"]
                        kind = "balken" if g["balken"] else "edited" if g["edited"] else "ordinary"
                        state = classify(font, code, fonts, verified)
                        totals["glyphs"] += 1
                        local[state] += 1
                        by_kind[kind][state] += 1
                        width = g.get("width")
                        geometry[kind + ":" + state][
                            "plusy=" + ("zero" if g["plus_y"] == 0 else "nonzero") +
                            ",width=" + ("unknown" if width is None else "zero" if width == 0 else "nonzero")] += 1
                        if state in ("missing", "unknown", "fallback"):
                            exceptions[state][f"{font}:{code:02X}"] += 1
                        if state in ("missing", "unknown"):
                            samples.append(dict(font=font, code=f"{code:02X}", kind=kind,
                                state=state, offset=g["offset"], start=g["start"],
                                plus_y=g["plus_y"], width=width, options=g["goptions"],
                                points=g.get("points")))
            result = "unknown_resource" if local["unknown"] else "missing_glyph" if local["missing"] else "resolved"
            outcomes[result] += 1
            if samples:
                details.append(dict(status=result, counts=dict(local), glyphs=samples, **path))
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
            outcomes["error"] += 1
            details.append(dict(status="error", error=str(exc), **path))
    report = dict(version="V65", totals=dict(totals), outcomes=dict(outcomes),
                  font_keys=len(fonts), rejected_fonts=rejected,
                  by_kind=by_kind, geometry=geometry, exceptions=exceptions, details=details)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"])
    return int(bool(totals["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
