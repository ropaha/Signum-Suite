"""Compare ABCD1114 binary text records with a Signum text-mask export."""
import argparse
import json
import re
import struct
from collections import Counter
from pathlib import Path
from parse_lines import MAGIC, parse_lines

SUMMARY = re.compile(r"^\s*(.+?)\s+(\d+)\s+(\d+)\s+(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s*$")


def read_lst(raw):
    # Signum exports in Windows ANSI; 0xB7 denotes a space in the listing.
    text = raw.decode("cp1252")
    lines, summaries = [], []
    pending = None
    for row in text.splitlines():
        if re.match(r"^ZEILE:\s*\d+", row):
            lines.append([])
            pending = None
            continue
        if not lines:
            m = SUMMARY.fullmatch(row)
            if m and "\\" in m[1]:
                font, spacing, width, value, height, gap, length = m.groups()
                summaries.append(dict(font=font, spacing_percent=int(spacing),
                    width_percent=int(width), text=value.replace("·", " "),
                    height=int(height), gap=int(gap), length=int(length)))
            continue
        if not row.startswith("|"):
            continue
        parts = row.split("|")[1:]
        if len(parts) == 2 and len(parts[0]) == 1:
            pending = parts[0]
            continue
        if pending is not None and parts[0] in ("T", "F"):
            parts = [pending, pending] + parts
            pending = None
        if len(parts) < 22 or parts[2] not in ("T", "F"):
            continue
        try:
            lines[-1].append(dict(code=250 if parts[0] == "·" else ord(parts[0]),
                width=int(parts[3]), height=int(parts[4]), plus_y=int(parts[5]),
                scale_x=float(parts[6]), scale_y=float(parts[7]),
                vx=int(parts[8]), vy=int(parts[9]), points=int(parts[18]),
                edited=bool(int(parts[21], 2) & 2)))
        except (ValueError, TypeError) as exc:
            raise ValueError("Malformed glyph row") from exc
    if not summaries or len(summaries) != len(lines):
        raise ValueError("Missing or inconsistent LST line tables")
    return list(zip(summaries, lines))


def compare(data, reference):
    if not data.startswith(MAGIC):
        raise ValueError("Only ABCD1114 is supported")
    actual = parse_lines(data)
    checks, mismatches = Counter(), []
    def check(field, a, b, line=0, glyph=0, tolerance=None):
        checks[field] += 1
        equal = abs(a-b) <= tolerance if tolerance is not None else a == b
        if not equal:
            mismatches.append(dict(field=field, line=line, glyph=glyph))
    check("lines", len(actual), len(reference))
    for i, (line, (summary, rows)) in enumerate(zip(actual, reference), 1):
        for field in ("font", "spacing_percent", "width_percent", "height", "gap", "length"):
            a, b = line[field], summary[field]
            if field == "font":
                a, b = a.casefold(), b.casefold()
            check(field, a, b, i)
        check("glyph_count", len(line["glyphs"]), len(rows), i)
        check("text", line["preview"], summary["text"], i)
        for j, (g, ref) in enumerate(zip(line["glyphs"], rows), 1):
            p = g["offset"]
            check("code", g["code"], ref["code"], i, j)
            for field in ("scale_x", "scale_y"):
                check(field, g[field], ref[field], i, j, .005001)
            for field, offset in (("vx",13), ("vy",17), ("width",31)):
                if p+offset+4 > len(data):
                    mismatches.append(dict(field=field, line=i, glyph=j, reason="truncated"))
                    continue
                check(field, struct.unpack_from("<i",data,p+offset)[0],ref[field],i,j)
            check("edited", g["edited"], ref["edited"], i,j)
            if g["edited"]:
                start = g["record_offset"]
                plus_y, width, height, size = struct.unpack_from("<4I",data,start)
                for field, value in (("plus_y",plus_y),("width",width),("height",height),("points",size//5)):
                    check("digi_"+field,value,ref[field],i,j)
    return dict(checks=dict(checks), mismatches=mismatches)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("TB2","LST"))
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    results = []
    for i,(tb2,lst) in enumerate(args.pair,1):
        try:
            result = compare(Path(tb2).read_bytes(),read_lst(Path(lst).read_bytes()))
        except (OSError,ValueError) as exc:
            result = dict(error=type(exc).__name__)
        results.append(dict(pair=i,**result))
    report = dict(pairs=results, errors=sum("error" in r for r in results),
                  mismatches=sum(len(r.get("mismatches",[])) for r in results))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Pairs:",len(results),"Errors:",report["errors"],"Mismatches:",report["mismatches"])
    return int(bool(report["errors"] or report["mismatches"]))


if __name__ == "__main__":
    raise SystemExit(main())
