"""Find text groups without using the line scanner as an entry point."""
import argparse
import json
import re
import struct
from collections import Counter
from pathlib import Path
from parse_groups import read_group
from parse_blocks import parse_blocks, signature
from parse_lines import MAGIC

ONE = struct.pack("<d", 1.0)

IDENTITY = (1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
EMPTY_SUFFIX = struct.pack("<I16d",1,*IDENTITY)+bytes(6)

def empty_group(data):
    if data.startswith(MAGIC) and data.endswith(EMPTY_SUFFIX):
        return dict(start=len(data)-len(EMPTY_SUFFIX)+4,end=len(data)-5,
                    matrix=IDENTITY,count=0,lines=[])
    # Observed preview trailer: five bytes, complete BMP, 196 trailing bytes.
    prefix=EMPTY_SUFFIX[:-5]+bytes(4)+b"\x01BM"
    for m in re.finditer(re.escape(prefix),data):
        bmp=m.end()-2
        if bmp+54>len(data): continue
        size=struct.unpack_from("<I",data,bmp+2)[0]
        if size>=54 and bmp+size+196==len(data):
            return dict(start=m.start()+4,end=bmp-5,matrix=IDENTITY,count=0,lines=[])
    return None

def discover(data):
    groups = []
    end = 0
    for m in re.finditer(re.escape(ONE), data):
        start = m.start()-120
        if start < max(4,end) or start+129 > len(data):
            continue
        count = struct.unpack_from("<I",data,start-4)[0]
        if not 0 < count <= 10000:
            continue
        pos = start
        found = []
        for _ in range(count):
            group = read_group(data,pos)
            if group is None:
                break
            found.append(group)
            pos = group["end"]
        if len(found) == count:
            groups.extend(found)
            end = pos
    if not groups:
        empty=empty_group(data)
        if empty is not None:
            groups.append(empty)
    return groups

def compare(data):
    groups = discover(data)
    lines = [line for group in groups for line in group["lines"]]
    ref = parse_blocks(data)
    return dict(equal=signature(lines)==signature(ref), groups=len(groups),
                lines=len(lines), reference_lines=len(ref),
                glyphs=sum(l["count"] for l in lines),
                first_group_offsets=[groups[0]["start"]] if groups else [])

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,equal=0,different=0,errors=0)
    offsets=Counter()
    for f in files:
        try:
            data=f.read_bytes()
            if not data.startswith(MAGIC):
                continue
            totals["modern"]+=1
            result=compare(data)
            offsets.update(result.pop("first_group_offsets"))
            totals["equal" if result.pop("equal") else "different"]+=1
            totals.update(result)
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals,first_group_offsets=dict(offsets))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(dict(totals))
    return int(bool(totals["different"] or totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
