"""V65: compare historical header counts with current FN3 resources."""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter, defaultdict
from pathlib import Path
from profile_0854 import probe
from profile_glyph_counts import FORMATS

UMLAUT_UPPER = {0x84: 0x8e, 0x94: 0x99, 0x81: 0x9a}

BREITNUT_FALLBACK = {0x81: 0x55, 0x8e: 0x41, 0x99: 0x4f, 0x9a: 0x55, 0xe1: 0x42}

GLYPH_FALLBACKS = {
    "breitnut": BREITNUT_FALLBACK,
    "signum standard\\breitnut": BREITNUT_FALLBACK,
    "ablage\\grotesk": {0xe1: 0x42},
    "ablage\\ehrwal": {0x99: 0x4f, 0x94: 0x6f, 0x9a: 0x55, 0x81: 0x75},
    "grotesk3": {0xe1: 0x42},
    "signum standard\\grotesk3": {0xe1: 0x42},
}

# Exact resource identity; Test-03 confirms that '?' and 's' are invalid.
GROTESK2_SHA256 = "eb3a4900ed574aeb5529aed49a40142db8a264c11d0d00f49fe785acb6b7bdc4"
GROTESK2_INVALID = frozenset((0x3f, 0x73))
GROTESK2_FALLBACK = {0x84: 0x41, 0x8e: 0x41, 0x94: 0x4f,
                     0x99: 0x4f, 0x81: 0x55, 0x9a: 0x55, 0xe1: 0x42}

def key(name):
    return name.replace("/", "\\").casefold().removesuffix(".fn3")

def catalog(root):
    fonts = defaultdict(list)
    rejected = []
    verified_grotesk2 = set()
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".fn3", ".fn2", ".fnt"):
            continue
        d = f.read_bytes()
        name = str(f.relative_to(root))
        reason = None
        if f.suffix.lower() == ".fn3" and hashlib.sha256(d).hexdigest() == GROTESK2_SHA256:
            fonts[key(name)].append(frozenset(d[122:165]) - GROTESK2_INVALID)
            verified_grotesk2.add(key(name))
            continue
        if d.startswith(b"\x1fFONT-TABELLE NICHT GELADEN"):
            reason = "font_not_loaded"
        elif f.suffix.lower() != ".fn3":
            reason = "unsupported_extension"
        elif len(d) < 122:
            reason = "short_header"
        elif not (d[1:12] == b'SIGNUM FONT' or d.startswith(b'\x07NoCoFNT')):
            reason = "unknown_signature"
        elif d[85:89] not in (bytes.fromhex("1602cdab"), bytes(4)):
            reason = "unknown_version"
        elif not d[121] or 122+d[121] > len(d):
            reason = "invalid_table_length"
        elif len(set(d[122:122+d[121]])) != d[121]:
            reason = "duplicate_table_entries"
        if reason:
            rejected.append(dict(file=name, reason=reason,
                                 signature=d[:16].hex(), version=d[85:89].hex()))
            continue
        fonts[key(name)].append(frozenset(d[122:122+d[121]]))
    return fonts, rejected, verified_grotesk2

def record_bytes(profiles, fmt, state, raw):
    groups = profiles.setdefault(fmt, {})
    if state not in groups:
        groups[state] = [Counter() for _ in raw]
    for histogram, value in zip(groups[state], raw):
        histogram[value] += 1

def summarize_bytes(profiles):
    report = {}
    for fmt, groups in profiles.items():
        if "valid" not in groups or "missing" not in groups:
            report[fmt] = dict(histograms=groups, best_candidates=[], perfect_candidates=[])
            continue
        valid, missing = groups["valid"], groups["missing"]
        candidates = []
        for offset, (v, m) in enumerate(zip(valid, missing)):
            # Exclude original character code from candidate rules.
            if offset == 57:
                continue
            for value in m:
                candidates.append(dict(offset=offset, mask=255, value=value,
                                       missing_hits=m[value], valid_hits=v[value]))
            for bit in range(8):
                mask = 1 << bit
                for value in (0, mask):
                    candidates.append(dict(offset=offset, mask=mask, value=value,
                        missing_hits=sum(n for b,n in m.items() if b & mask == value),
                        valid_hits=sum(n for b,n in v.items() if b & mask == value)))
        candidates.sort(key=lambda x: (x["valid_hits"] != 0, -x["missing_hits"], x["valid_hits"]))
        report[fmt] = dict(histograms=groups, best_candidates=candidates[:100],
                           perfect_candidates=[x for x in candidates if x["valid_hits"] == 0 and x["missing_hits"] == sum(missing[0].values())])
    return report

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--fonts", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    if not args.fonts.is_dir():
        ap.error("--fonts must be a directory")
    fonts, rejected, verified_grotesk2 = catalog(args.fonts)
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals = Counter(files=len(files), matched=0, errors=0)
    outcomes = defaultdict(Counter)
    unresolved_fonts = Counter()
    details = []
    by_font_year = Counter()
    uppercase_fallbacks = Counter()
    replacement_fallbacks = Counter()
    plusy_matrix = defaultdict(Counter)
    plusy_header = defaultdict(Counter)
    plusy_examples = defaultdict(list)
    byte_profiles = {}
    exceptional_records = defaultdict(list)
    for f in files:
        try:
            with f.open("rb") as stream:
                marker = stream.read(4)
                if marker not in FORMATS:
                    continue
                d = marker+stream.read()
            fmt, reader, ls, gs = FORMATS[marker]
            totals["matched"] += 1
            status, row = probe(d, object_reader=reader, header_size=36,
                                glyph_size=gs, glyph_total_offset=32, line_size=ls)
            if status != "equal_eof":
                outcomes[fmt][status] += 1
                continue
            p = row["text_start"]
            missing = Counter()
            unknown = Counter()
            spaces = 0
            zero_nonspace = 0
            for _ in range(row["lines"]):
                n, count = d[p], d[p+ls-1]
                font = d[p+1:p+1+n].decode("latin-1")
                variants = fonts.get(key(font), [])
                special = key(font) in verified_grotesk2
                start = p+ls
                for q in range(start,start+count*gs,gs):
                    c = d[q+57]
                    plusy = struct.unpack_from("<i", d, q+44)[0]
                    zero = plusy == 0
                    if c == 0xfa:
                        plusy_matrix[fmt]["space_zero" if zero else "space_nonzero"] += 1
                        record_bytes(byte_profiles, fmt, "space", d[q:q+gs])
                        spaces += 1
                        continue
                    upper = c - 32 if 0x61 <= c <= 0x7a else UMLAUT_UPPER.get(c, c)
                    replacement = GLYPH_FALLBACKS.get(key(font), {}).get(c, c)
                    if special:
                        replacement = GROTESK2_FALLBACK.get(c, c)
                        if c in GROTESK2_INVALID:
                            upper = replacement = c
                    present = {c in v or upper in v or replacement in v for v in variants}
                    state = "unknown" if not variants or len(present) != 1 else ("valid" if next(iter(present)) else "missing")
                    record_bytes(byte_profiles, fmt, state, d[q:q+gs])
                    if state != "valid" or zero:
                        exceptional_records[fmt].append(dict(state=state, font=font, char=f"{c:02X}",
                            offset=q, raw=d[q:q+gs].hex(),
                            **({"file": str(f)} if args.include_paths else {})))
                    bucket = state + ("_zero" if zero else "_nonzero")
                    plusy_matrix[fmt][bucket] += 1
                    zero_nonspace += int(zero)
                    if bucket in ("valid_zero", "missing_nonzero", "unknown_zero", "unknown_nonzero"):
                        examples = plusy_examples[fmt + ":" + bucket]
                        if len(examples) < 100:
                            examples.append(dict(font=font, char=f"{c:02X}", plusy=plusy, offset=q,
                                                 **({"file": str(f)} if args.include_paths else {})))
                    if not variants or len(present) != 1:
                        unknown[font] += 1
                    elif not next(iter(present)):
                        missing[f"{font}:{c:02X}"] += 1
                    elif upper != c and all(c not in v and upper in v for v in variants):
                        uppercase_fallbacks[f"{font}:{c:02X}"] += 1
                    elif replacement != c and all(c not in v and upper not in v and replacement in v for v in variants):
                        replacement_fallbacks[f"{font}:{c:02X}->{replacement:02X}"] += 1
                p = start+count*gs
            delta = row["glyphs"]-row["expected_glyphs"]
            plusy_header[fmt][f"delta={delta},zero={zero_nonspace}"] += 1
            absent = sum(missing.values())
            uncertain = sum(unknown.values())
            unresolved_fonts.update(unknown)
            if uncertain:
                result = "unresolved_font"
            elif absent == delta:
                result = "warning_explained" if delta else "matching"
            else:
                result = "warning_unexplained" if delta else "new_discrepancy"
            outcomes[fmt][result] += 1
            if result == "new_discrepancy":
                year = next((part for part in reversed(f.parts[:-1]) if re.fullmatch(r"(?:19|20)\d{2}", part)), "unknown")
                for font in {k.rsplit(":", 1)[0] for k in missing}:
                    by_font_year[(font, year)] += 1
            if result != "matching":
                details.append(dict(format=fmt, status=result, stored=row["glyphs"],
                                    expected=row["expected_glyphs"], delta=delta,
                                    missing=dict(missing), unknown=dict(unknown),
                                    spaces_fa=spaces,
                                    **({"file":str(f)} if args.include_paths else {})))
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
            details.append(dict(error=str(exc), **({"file":str(f)} if args.include_paths else {})))
    report = dict(version="V65", totals=dict(totals), font_keys=len(fonts),
                  verified_grotesk2=sorted(verified_grotesk2), rejected_fonts=rejected, rejection_counts=dict(Counter(x['reason'] for x in rejected)), outcomes=outcomes,
                  unresolved_fonts=unresolved_fonts, uppercase_fallbacks=dict(uppercase_fallbacks), replacement_fallbacks=dict(replacement_fallbacks),
                  plusy_matrix=plusy_matrix, plusy_header=plusy_header, plusy_examples=plusy_examples,
                  byte_profiles=summarize_bytes(byte_profiles), exceptional_records=exceptional_records,
                  discrepancies_by_font_year=[dict(font=k[0], year=k[1], files=v) for k,v in sorted(by_font_year.items())], details=details)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"], dict(outcomes))
    return int(bool(totals["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
