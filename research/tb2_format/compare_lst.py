"""Compare ABCD1114 binary text records with a Signum text-mask export."""
import argparse
import json
import re
import struct
from collections import Counter
from pathlib import Path
from parse_lines import MAGIC, parse_lines, real48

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
                edited=bool(int(parts[21], 2) & 2),
                goptions=int(parts[21], 2),
                balken=int(parts[21], 2)==0x0440040D,
                matrix={key: float(value) for value,key in re.findall(
                    r"([-+]?\d+(?:\.\d+)?)\s*\[(\d,\d)\]", row)}))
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
    length_differences, matrix_differences = [], []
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
            if field == "length" and a != b:
                length_differences.append(dict(line=i, stored=a, exported=b, delta=b-a))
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
            check("balken", g.get("balken",False), ref["balken"], i,j)
            start = g["record_offset"]
            if start < 57:
                raise ValueError("Truncated glyph prefix")
            check("goptions", struct.unpack_from("<I",data,start-21)[0], ref["goptions"], i,j)
            if not g["edited"] and not g.get("balken"):
                check("plus_y", struct.unpack_from("<i",data,start-14)[0],ref["plus_y"],i,j)
            # The first four Real48 values appear to be a linear transform.
            # Do not assume the export uses the same matrix convention.
            keys = ("1,1","1,2","2,1","2,2")
            for k, key in enumerate(keys):
                if key not in ref["matrix"]:
                    continue
                a = real48(data[start-57+6*k:start-51+6*k])
                b = ref["matrix"][key]
                check("matrix_"+key,a,b,i,j,.005001)
                if abs(a-b) > .005001:
                    matrix_differences.append(dict(line=i,glyph=j,component=key,stored=a,exported=b))
            if g["edited"] or g.get("balken"):
                plus_y, width, height, size = struct.unpack_from("<4I",data,start)
                for field, value in (("plus_y",plus_y),("width",width),("height",height),("points",size//5)):
                    check("digi_"+field,value,ref[field],i,j)
    return dict(checks=dict(checks), mismatches=mismatches,
                length_differences=length_differences, matrix_differences=matrix_differences)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("TB2","LST"))
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    results = []
    for i,(tb2,lst) in enumerate(args.pair,1):
        try:
            result = compare(Path(tb2).read_bytes(),read_lst(Path(lst).read_bytes()))
        except FileNotFoundError as exc:
            print("Missing input:", exc.filename)
            result = dict(error=type(exc).__name__)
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
