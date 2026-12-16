"""V35: test ABCD0830 using the extended shared legacy probe."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import struct
from profile_0854 import probe

MAGIC = bytes.fromhex("3008cdab")

def object_0830(d, p):
    if p + 339 > len(d):
        return "short_object", p
    options, kind = struct.unpack_from("<II", d, p+36)
    if d[p+102:p+111] in (b"\x08IMAGESTN", b"\x08IMAGEBMP"):
        j = p+1156
        if d[j:j+3] == b"\xff\xd8\xff" or d[j:j+2] == b"BM":
            n = struct.unpack_from("<I", d, p+896)[0]
            end = j+n
            if n < 4 or end > len(d):
                return "image_boundary", p
            if d[j:j+2] == b"BM":
                if n < 14 or struct.unpack_from("<I", d, j+2)[0] != n:
                    return "image_boundary", p
            elif d[end-2:end] != b"\xff\xd9":
                return "image_boundary", p
            return "ok", end
        if p+640 <= len(d) and d[p+630:p+640] == bytes(10) and d[p+640:p+651] != b"\x0a$EMBEDDED$" and d[p+640:p+644] != b"\x03JPG":
            return "ok", p+640
        return "unknown_image", p
    if kind == 13 and options == 0x0d and d[p+57:p+62] == b"\x04TEXT":
        if p+598 > len(d):
            return "short_text_object", p
        return "ok", p+598+d[p+597]
    if kind == 12 and options == 0x0d and (d[p+57:p+69] == b"\x0bSOCKEL V1.0" or (d[:4] in (bytes.fromhex("0005cdab"), bytes.fromhex("5003cdab")) and d[p+57:p+64] == b"\x06SOCKEL")):
        return "ok", p+345
    if kind == 2 and options in (0x42e, 0x42f, 0x142f):
        n = struct.unpack_from("<I", d, p+69)[0]
        return "ok", p+339+3*n
    if kind == 2 and options == 0x40d:
        n = struct.unpack_from("<I", d, p+69)[0]
        return "ok", p+359+n
    if kind in (1, 2, 3) and options in (0x40f, 0x4040f, 0x40e, 0xc0f):
        n = struct.unpack_from("<I", d, p+69)[0]
        if n and n % 5 == 0:
            return "ok", p+374+n
        return "unknown_contour", p
    if kind in (1, 2, 3) and options in (0xf, 0x80f, 0x4080f, 0x4000f, 0x4080e, 0x80e, 0xe, 0x4000e):
        n = d[p+57]
        if n and n <= 255 and b"." in d[p+58:p+58+n]:
            return "ok", p+339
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
    for f in files:
        try:
            with f.open("rb") as stream:
                if stream.read(4) != MAGIC:
                    continue
                totals["matched"] += 1
                d = MAGIC + stream.read()
            status, row = probe(d, object_reader=object_0830)
            outcomes[status] += 1
            if len(samples[status]) < 10:
                if args.include_paths:
                    row["file"] = str(f)
                samples[status].append(row)
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
            if len(samples["error"]) < 10:
                samples["error"].append(dict(error=str(exc)))
    report = dict(version="V35", format="ABCD0830", baseline="V35", totals=dict(totals), outcomes=dict(outcomes), samples=dict(samples))
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["totals"], report["outcomes"])
    return int(bool(totals["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
