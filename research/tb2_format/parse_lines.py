"""Experimental ABCD1114 line reader; never modifies input files."""
import argparse
import json
import re
import struct
from pathlib import Path

HEADER = re.compile(rb"(?<![\x20-\x7e])[\x20-\x7e]{1,120}\x00{135,254}")
MAGIC = bytes.fromhex("1411cdab")


def real48(raw):
    if len(raw) != 6:
        raise ValueError("Real48 requires six bytes")
    if not raw[0]:
        return 0.0
    mantissa = int.from_bytes(raw[1:], "little")
    return (-1 if mantissa >> 39 else 1) * (1 + (mantissa & ((1 << 39)-1)) / 2**39) * 2.0**(raw[0]-129)


def parse_lines(data):
    if not data.startswith(MAGIC):
        return []
    lines = []
    for match in HEADER.finditer(data):
        s = match.start()
        p = s + 343
        if match.end() != s + 255 or p > len(data):
            continue
        count = data[s+285]
        if data[s+284] != 1 or not count or p+(count-1)*106+13 > len(data):
            continue
        gap, height, length, width = struct.unpack_from("<4H", data, s+255)
        glyphs = []
        for j in range(count):
            q = p+j*106
            glyphs.append(dict(offset=q, code=data[q],
                               scale_x=real48(data[q+1:q+7]),
                               scale_y=real48(data[q+7:q+13])))
        # Preserve raw codes; display mapping is provisional, not a font decoder.
        preview = "".join(" " if g["code"] == 250 else
                          chr(g["code"]) if 32 <= g["code"] < 127 else
                          "\\x%02X" % g["code"] for g in glyphs)
        lines.append(dict(offset=s, font=match.group().split(b"\0",1)[0].decode("ascii"),
                          count=count, gap=gap, height=height, length=length,
                          width_percent=width, spacing_percent=data[s+263],
                          flags=data[s+264], preview=preview, glyphs=glyphs))
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--include-text", action="store_true",
                    help="Include private text and glyph data in report")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in
                    (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in {".tb2", ".tbl"}})
    report = dict(files=0, modern=0, with_lines=0, lines=0, glyphs=0, errors=0, details=[])
    for f in files:
        report["files"] += 1
        try:
            data = f.read_bytes()
            if not data.startswith(MAGIC):
                continue
            report["modern"] += 1
            lines = parse_lines(data)
            report["with_lines"] += bool(lines)
            report["lines"] += len(lines)
            report["glyphs"] += sum(line["count"] for line in lines)
            if args.include_text:
                report["details"].append(dict(path=str(f), lines=lines))
        except OSError:
            report["errors"] += 1
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print({k:v for k,v in report.items() if k != "details"})


if __name__ == "__main__":
    main()
