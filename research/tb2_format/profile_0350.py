"""V49: probe ABCD0350 with short header and fixed 80-byte glyphs."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import struct
from profile_0854 import probe

MAGIC = bytes.fromhex("5003cdab")

def object_0350(d, p):
    if p + 114 > len(d):
        return "short_object", p
    options, kind = struct.unpack_from("<II", d, p+36)
    n = d[p+57]
    if kind == 12 and options in (0x0d, 0x0c) and d[p+58:p+58+n].lower() in (b"sockel", b"sockel v1.0"):
        if p + 120 > len(d):
            return "short_object", p
        return "ok", p+120
    if kind == 13 and options == 0x0d and d[p+57:p+62] == b"\x04TEXT":
        if p + 136 > len(d):
            return "short_text_object", p
        return "ok", p+136+d[p+135]
    if kind == 14 and options == 0x0f and d[p+57:p+61] == b"\x03DIM":
        return "ok", p+149
    if kind == 2 and options in (0x142f, 0x142e):
        count = struct.unpack_from("<I", d, p+69)[0]
        return "ok", p+114+3*count
    if kind == 0 and options == 0x0f and 0 < n <= 56:
        if d[p+58:p+58+n].lower().endswith((b".orn", b".bau")):
            return "ok", p+114
    if ((kind in (1, 2) and options == 0x0d) or
            (kind == 2 and options == 0x8d)) and 0 < n <= 56:
        if d[p+58:p+58+n].lower().endswith({1: b".stn", 2: b".orn"}[kind]):
            return "ok", p+114
    if kind == 2 and options == 0x40d:
        count = struct.unpack_from("<I", d, p+69)[0]
        if count and p+134+count <= len(d):
            return "ok", p+134+count
        return "unknown_object", p
    if kind == 2 and options == 0x80f and n == 0:
        if d[p+58:p+74].lower() == b"\x00rn\\w_opre04.orn":
            return "ok", p+114
    if ((kind in (1, 2) and options in (0x0e, 0x80e)) or
            (kind == 1 and options in (0x4080e, 0x4000e))) and 0 < n <= 56:
        if d[p+58:p+58+n].lower().endswith({1: b".stn", 2: b".orn"}[kind]):
            return "ok", p+114
    if kind in (1, 2, 3) and options in (0x0f, 0x80f, 0x4080f, 0x4000f) and 0 < n <= 56:
        name = d[p+58:p+58+n].lower()
        if name.endswith({1: b".stn", 2: b".orn", 3: b".bau"}[kind]):
            return "ok", p+114
    return "unknown_object", p

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), matched=0, errors=0)
    outcomes = Counter()
    samples = defaultdict(list)
    warnings = Counter()
    warning_samples = []
    for f in files:
        try:
            with f.open("rb") as stream:
                if stream.read(4) != MAGIC:
                    continue
                totals["matched"] += 1
                d = MAGIC + stream.read()
            status, row = probe(d, object_reader=object_0350, header_size=36, glyph_size=80, glyph_total_offset=32, line_size=49)
            outcomes[status] += 1
            if row.get('glyph_count_warning'):
                warnings[row['glyph_count_warning']] += 1
                if len(warning_samples) < 10:
                    sample = dict(row)
                    if args.include_paths:
                        sample['file'] = str(f)
                    warning_samples.append(sample)
            if len(samples[status]) < 10:
                if args.include_paths:
                    row["file"] = str(f)
                samples[status].append(row)
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
            if len(samples["error"]) < 10:
                samples["error"].append(dict(error=str(exc)))
    report = dict(version="V49", format="ABCD0350", baseline="ABCD0500 V41", totals=dict(totals), outcomes=dict(outcomes), samples=dict(samples), warnings=dict(warnings), warning_samples=warning_samples)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"], report["warnings"])
    return int(bool(totals["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
