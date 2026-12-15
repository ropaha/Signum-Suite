"""Profile the sequential ABCD1114 file header and pre-text region."""
import argparse
import json
import struct
import math
from pathlib import Path
from collections import Counter
from parse_lines import MAGIC, real48
from discover_groups import discover

def read_header(data):
    if not data.startswith(MAGIC):
        raise ValueError("Unsupported version")
    pos=4
    strings=[]
    for _ in range(2):
        if pos+4>len(data):
            raise ValueError("Truncated string length")
        n=struct.unpack_from("<I",data,pos)[0]
        pos+=4
        if not 0<n<=4096 or pos+n>len(data):
            raise ValueError("Invalid string length")
        strings.append(data[pos:pos+n].decode("latin-1"))
        pos+=n
    if pos+20>len(data):
        raise ValueError("Truncated dimensions")
    values=[real48(data[pos+i:pos+i+6]) for i in (2,8,14)]
    return dict(version=strings[0],exe=strings[1],unknown=data[pos:pos+2].hex(),
                width=values[0],height=values[1],factor=values[2],end=pos+20)

def profile(data):
    h=read_header(data)
    groups=discover(data)
    stop=groups[0]["start"]-4 if groups else len(data)
    j=data.find(b"\xff\xd8\xff",h["end"],stop)
    e=data.rfind(b"\xff\xd9",h["end"],stop) if j>=0 else -1
    return h,dict(groups=len(groups),prefix_bytes=stop-h["end"],
                  jpeg_candidate=j>=0 and e>j,
                  jpeg_gap=stop-e-2 if e>j>=0 else None)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,headers=0,errors=0,with_groups=0,jpeg_candidates=0)
    versions,ends,factors,unknown,gaps=Counter(),Counter(),Counter(),Counter(),Counter()
    for f in files:
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC):
                continue
            totals["modern"]+=1
            h,x=profile(d)
            totals["headers"]+=1
            totals["with_groups"]+=bool(x["groups"])
            totals["jpeg_candidates"]+=x["jpeg_candidate"]
            versions[h["version"]]+=1
            ends[h["end"]]+=1
            factors[str(round(h["factor"],8))]+=1
            unknown[h["unknown"]]+=1
            if x["jpeg_gap"] is not None:
                gaps[x["jpeg_gap"]]+=1
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals,versions=dict(versions),header_ends=dict(ends),factors=dict(factors),
                unknown_bytes=dict(unknown),jpeg_candidate_gaps=dict(gaps))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(dict(totals))
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
