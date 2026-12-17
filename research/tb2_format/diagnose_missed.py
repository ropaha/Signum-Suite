"""Read-only diagnosis of modern files missed entirely by structure parser."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.tb2_format.legacy.muster import _counter_font_entries, extract_counter_lines
from parse_lines import MAGIC, HEADER, parse_lines


def describe(data, entry, matches):
    start, font, pos, stride, profile = entry
    name_len = data[start-1] if start else 0
    count = data[start+285] if start+285 < len(data) else None
    marker = data[start+284] if start+284 < len(data) else None
    match = matches.get(start)
    reasons = []
    if not match:
        reasons.append("no_ascii_padding_match")
    elif match.end() != start+255:
        reasons.append("padding_end_mismatch")
    if marker != 1:
        reasons.append("marker_not_one")
    if not count:
        reasons.append("count_zero_or_missing")
    if count and start+343+(count-1)*106+13 > len(data):
        reasons.append("106_bounds")
    if pos-start != 343:
        reasons.append("different_glyph_offset")
    if stride != 106:
        reasons.append("different_stride")
    if not reasons:
        reasons.append("unexplained")
    raw = data[start:start+name_len]
    padding = data[start+name_len:start+255] if 0 < name_len <= 255 else b""
    return dict(font=font, font_length=name_len, font_ascii=raw.isascii(),
                padding_length=len(padding), padding_nonzero=sum(b!=0 for b in padding),
                regex_length=match.end()-start if match else None,
                marker=marker, count=count, glyph_offset=pos-start,
                stride=stride, profile=profile, reasons=reasons)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    report = dict(files=0, modern=0, no_structure=0, missed=0,
                  both_empty=0, errors=0, entries=0, reasons={}, strides={},
                  profiles={}, details=[])
    reasons, strides, profiles = Counter(), Counter(), Counter()
    for path in sorted(args.root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".tb2",".tbl"}:
            continue
        report["files"] += 1
        try:
            data = path.read_bytes()
            if not data.startswith(MAGIC):
                continue
            report["modern"] += 1
            if parse_lines(data):
                continue
            report["no_structure"] += 1
            old, warnings = extract_counter_lines(data)
            if not any(glyphs for _,glyphs in old):
                report["both_empty"] += 1
                continue
            report["missed"] += 1
            matches = {m.start():m for m in HEADER.finditer(data)}
            rows = [describe(data,e,matches) for e in _counter_font_entries(data)]
            report["entries"] += len(rows)
            for row in rows:
                reasons.update(row["reasons"])
                strides[str(row["stride"])] += 1
                profiles[str(row["profile"])] += 1
            detail = dict(id=report["missed"], old_lines=len(old),
                          old_glyphs=sum(len(g) for _,g in old),
                          warnings=len(warnings), entries=rows)
            if args.include_paths:
                detail["path"] = str(path.relative_to(args.root))
            report["details"].append(detail)
        except Exception as exc:
            report["errors"] += 1
            report.setdefault("error_types", []).append(type(exc).__name__)
    report.update(reasons=dict(reasons),strides=dict(strides),profiles=dict(profiles))
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="details"},indent=2))


if __name__ == "__main__":
    main()
