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


# HEADER remains available for the original diagnostic tool.
FONT_NAME = re.compile(r"[A-Za-z0-9À-ÖØ-öø-ÿ_ .()#&+'-]+(?:[\\/][A-Za-z0-9À-ÖØ-öø-ÿ_ .()#&+'-]+)*")


def candidates(data):
    """Anchor on the observed line type; read the Pascal-style name."""
    for match in re.finditer(rb"\x01", data):
        s = match.start()-284
        if s < 5 or s+343 > len(data):
            continue
        n = data[s-1]
        count = data[s+285]
        if not n or not count or s+343+(count-1)*106+13 > len(data):
            continue
        raw = data[s:s+n]
        font = raw.decode("latin-1")
        if not FONT_NAME.fullmatch(font) or not any(c.isalpha() for c in font):
            continue
        if any(not part.strip() for part in re.split(r"[\\/]",font)):
            continue
        # Independent plausibility checks, not Real48 exponent profiles.
        _, height, _, width = struct.unpack_from("<4H",data,s+255)
        if not height or not width:
            continue
        yield s, font


def plausible_geometry(line):
    return all(0.001 <= abs(g[k]) <= 100 for g in line['glyphs']
               for k in ('scale_x', 'scale_y'))


def read_glyphs(data, p, count):
    """Walk records using the observed preceding Digi flag."""
    glyphs = []
    for j in range(count):
        edited = data[p-21:p-19] == b"\x0f\x04"
        start = p
        options = int.from_bytes(data[p-21:p-17], "little")
        balken = options == 0x0440040D
        if edited or balken:
            if p+20 > len(data):
                return []
            n = int.from_bytes(data[p+12:p+16], "little")
            if not n or n % 5 or p+(60 if balken else 20)+n+13 > len(data):
                return []
            p += (60 if balken else 20)+n
        if p+13 > len(data) or data[p] < 32:
            return []
        glyphs.append(dict(offset=p, code=data[p],
                           scale_x=real48(data[p+1:p+7]),
                           scale_y=real48(data[p+7:p+13]),
                           edited=edited, balken=balken, record_offset=start))
        p += 281 if balken else (137 if edited else 106)
    return glyphs


def parse_lines(data, *, geometry=True):
    if not data.startswith(MAGIC):
        return []
    lines = []
    for s, font in candidates(data):
        p = s + 343
        count = data[s+285]
        if data[s+284] != 1 or not count or p+(count-1)*106+13 > len(data):
            continue
        gap, height, length, width = struct.unpack_from("<4H", data, s+255)
        glyphs = read_glyphs(data, p, count)
        if not glyphs:
            continue
        # Preserve raw codes; display mapping is provisional, not a font decoder.
        preview = "".join(" " if g["code"] == 250 else
                          chr(g["code"]) if 32 <= g["code"] < 127 else
                          "\\x%02X" % g["code"] for g in glyphs)
        lines.append(dict(offset=s, font=font,
                          count=count, gap=gap, height=height, length=length,
                          width_percent=width, spacing_percent=data[s+263],
                          flags=data[s+264], preview=preview, glyphs=glyphs))
    return [line for line in lines if plausible_geometry(line)] if geometry else lines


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
