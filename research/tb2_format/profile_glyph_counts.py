"""V51: inventory historical glyph-count discrepancies without changing readers."""
import argparse
import hashlib
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path
from profile_0854 import probe
from profile_0350 import object_0350
from profile_0830 import object_0830

FORMATS = {
    bytes.fromhex("5003cdab"): ("ABCD0350", object_0350, 49, 80),
    bytes.fromhex("2507cdab"): ("ABCD0725", object_0830, 287, 587),
}

def inspect(d, row, line_size, glyph_size):
    p = row["text_start"]
    lines = []
    chars = Counter()
    options = Counter()
    for _ in range(row["lines"]):
        n = d[p]
        count = d[p+line_size-1]
        font = d[p+1:p+1+n].decode("latin-1")
        start = p+line_size
        glyphs = []
        for q in range(start, start+count*glyph_size, glyph_size):
            char = d[q+57]
            opt = struct.unpack_from("<I", d, q+36)[0]
            chars[f"{char:02X}"] += 1
            options[f"{opt:08X}"] += 1
            glyphs.append(dict(offset=q, char=f"{char:02X}", options=f"{opt:08X}",
                               prefix=d[q:q+80].hex()))
        lines.append(dict(offset=p, font=font, count=count,
                          header=d[p:start].hex(), glyphs=glyphs))
        p = start+count*glyph_size
    if p != len(d):
        raise ValueError("diagnostic traversal disagrees with EOF")
    return dict(lines=lines, char_counts=dict(chars), option_counts=dict(options),
                empty_lines=sum(line["count"] == 0 for line in lines),
                spaces_fa=chars["FA"], spaces_20=chars["20"],
                non_ascii=sum(v for k,v in chars.items() if int(k,16)>=128))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--include-paths", action="store_true")
    args = ap.parse_args()
    files = sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                    if f.is_file() and f.suffix.lower() in (".tb2", ".tbl")})
    totals = Counter(files=len(files), matched=0, errors=0)
    outcomes = defaultdict(Counter)
    deltas = defaultdict(Counter)
    controls = defaultdict(lambda: defaultdict(Counter))
    groups = {}
    failures = []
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
            outcomes[fmt][status] += 1
            if status != "equal_eof":
                failures.append(dict(format=fmt, status=status, **row,
                                     **({"file":str(f)} if args.include_paths else {})))
                continue
            delta = row["glyphs"]-row["expected_glyphs"]
            deltas[fmt][str(delta)] += 1
            bucket = controls[fmt]["warning" if delta else "matching"]
            bucket["files"] += 1
            p = row["text_start"]
            for _ in range(row["lines"]):
                count = d[p+ls-1]
                bucket["lines"] += 1
                bucket["empty_lines"] += int(count == 0)
                start = p+ls
                for q in range(start,start+count*gs,gs):
                    bucket[f"char_{d[q+57]:02X}"] += 1
                    bucket[f"option_{struct.unpack_from('<I',d,q+36)[0]:08X}"] += 1
                p = start+count*gs
            if not delta:
                continue
            digest = hashlib.sha256(d).hexdigest()
            if digest not in groups:
                groups[digest] = dict(format=fmt, sha256=digest, size=len(d),
                                      occurrences=0, summary=row,
                                      **inspect(d,row,ls,gs))
            group = groups[digest]
            group["occurrences"] += 1
            if args.include_paths:
                group.setdefault("files", []).append(str(f))
        except (OSError, ValueError, struct.error) as exc:
            totals["errors"] += 1
            failures.append(dict(error=str(exc), **({"file":str(f)} if args.include_paths else {})))
    report = dict(version="V51", totals=dict(totals), outcomes=outcomes,
                  deltas=deltas, controls=controls, unique_warning_files=len(groups),
                  warning_occurrences=sum(g["occurrences"] for g in groups.values()),
                  warning_groups=list(groups.values()), failures=failures)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"], dict(deltas), "unique warnings:", len(groups))
    return int(bool(totals["errors"] or failures))

if __name__ == "__main__":
    raise SystemExit(main())
