"""Experimental sequential text-group reader, anchored by the existing scanner."""
import argparse
import json
import math
import struct
from collections import Counter
from pathlib import Path
from parse_blocks import parse_blocks, walk, signature
from parse_lines import MAGIC, FONT_NAME, plausible_geometry


def read_line(data, start):
    if start < 0 or start+287 > len(data):
        return None
    n=data[start]
    font=data[start+1:start+1+n].decode("latin-1")
    count=data[start+286]
    if not n or not count or data[start+285]!=1 or not FONT_NAME.fullmatch(font):
        return None
    gap,height,length,width=struct.unpack_from("<h3H",data,start+256)
    if not height or not width:
        return None
    glyphs=walk(data,start+287,count)
    if not glyphs:
        return None
    line=dict(offset=start+1,font=font,count=count,glyphs=glyphs,
              gap=gap,height=height,length=length,width_percent=width,
              spacing_percent=data[start+264],flags=data[start+265],
              vy=struct.unpack_from("<i",data,start+281)[0])
    if not plausible_geometry(line):
        return None
    last=glyphs[-1]
    end=last["offset"]+49+(175 if last.get("balken") else 31*last["edited"])
    if end>len(data):
        return None
    return line,end


def read_group(data,start):
    if start<0 or start+129>len(data):
        return None
    matrix=struct.unpack_from("<16d",data,start)
    count=data[start+128]
    if not count or not all(math.isfinite(x) for x in matrix):
        return None
    # Observed homogeneous affine matrix; provisional acceptance rule.
    if any(abs(matrix[i])>1e-8 for i in (3,7,11)) or abs(matrix[15]-1)>1e-8:
        return None
    lines=[]
    pos=start+129
    for _ in range(count):
        result=read_line(data,pos)
        if result is None:
            return None
        line,pos=result
        lines.append(line)
    return dict(start=start,end=pos,matrix=matrix,count=count,lines=lines)


def compare(data):
    reference=parse_blocks(data)
    groups=[]
    failures=0
    end=-1
    for line in reference:
        start=line["offset"]-1
        if start<end:
            continue
        group=read_group(data,start-129)
        if group is None:
            failures+=1
            continue
        groups.append(group)
        end=group["end"]
    lines=[line for group in groups for line in group["lines"]]
    return dict(equal=signature(reference)==signature(lines),groups=len(groups),
                reference_lines=len(reference),lines=len(lines),
                glyphs=sum(l["count"] for l in lines),failed_anchors=failures,
                negative_gaps=sum(l["gap"]<0 for l in lines),
                vy_matches=sum(all(g.get("vy")==l["vy"] for g in l["glyphs"]) for l in lines),
                nonidentity_groups=sum(any(abs(a-b)>1e-8 for a,b in zip(g["matrix"],(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1))) for g in groups))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,equal=0,different=0,errors=0)
    for f in files:
        try:
            data=f.read_bytes()
            if not data.startswith(MAGIC):
                continue
            totals["modern"]+=1
            r=compare(data)
            totals["equal" if r.pop("equal") else "different"]+=1
            totals.update(r)
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    args.output.write_text(json.dumps(dict(totals),indent=2),encoding="utf-8")
    print(dict(totals))
    return int(bool(totals["different"] or totals["errors"]))


if __name__=="__main__":
    raise SystemExit(main())
