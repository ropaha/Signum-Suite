"""Experimental prefix-oriented ABCD1114 glyph walker."""
import argparse
import json
import struct
from pathlib import Path
from collections import Counter
from parse_lines import MAGIC, candidates, real48, plausible_geometry, parse_lines


def walk(data, start, count):
    glyphs = []
    for _ in range(count):
        if start < 0 or start+70 > len(data):
            return []
        matrix = [real48(data[start+i:start+i+6]) for i in range(0,36,6)]
        options = struct.unpack_from("<I",data,start+36)[0]
        plus_y = struct.unpack_from("<i",data,start+43)[0]
        record = start+57
        edited = options & 0xffff == 0x040f
        balken = options == 0x0440040D
        p = record
        if edited or balken:
            if p+20 > len(data):
                return []
            plus_y, digi_width, digi_height, size = struct.unpack_from("<4I",data,p)
            if not size or size%5 or p+(60 if balken else 20)+size+13 > len(data):
                return []
            p += (60 if balken else 20)+size
        if p+13 > len(data) or data[p]<32:
            return []
        glyph = dict(start=start, offset=p, record_offset=record,
                     code=data[p], edited=edited, balken=balken, matrix=matrix,
                     goptions=options, plus_y=plus_y,
                     scale_x=real48(data[p+1:p+7]), scale_y=real48(data[p+7:p+13]))
        if p+35 <= len(data):
            glyph.update(vx=struct.unpack_from("<i",data,p+13)[0],
                         vy=struct.unpack_from("<i",data,p+17)[0],
                         width=struct.unpack_from("<i",data,p+31)[0])
        if edited or balken:
            glyph.update(digi_width=digi_width,digi_height=digi_height,points=size//5)
        glyphs.append(glyph)
        start = p+49+(175 if balken else (31 if edited else 0))
    return glyphs


def parse_blocks(data):
    if not data.startswith(MAGIC):
        return []
    lines = []
    for s,font in candidates(data):
        count = data[s+285]
        glyphs = walk(data,s+286,count)
        if not glyphs:
            continue
        line = dict(offset=s,font=font,count=count,glyphs=glyphs)
        if plausible_geometry(line):
            lines.append(line)
    return lines


def signature(lines):
    return [(line["offset"],line["font"],line["count"],
             [(g["offset"],g["code"],g["edited"],g.get("balken",False),g["scale_x"],g["scale_y"])
              for g in line["glyphs"]]) for line in lines]


def compare(data):
    old,new = parse_lines(data),parse_blocks(data)
    glyphs = [g for line in new for g in line["glyphs"]]
    return dict(equal=signature(old)==signature(new),lines=len(new),glyphs=len(glyphs),
                edited=sum(g["edited"] for g in glyphs),
                nonidentity=sum(any(abs(a-b)>1e-8 for a,b in zip(g["matrix"],(1,0,0,1,0,0))) for g in glyphs),
                incomplete_geometry=sum("width" not in g for g in glyphs))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,equal=0,different=0,errors=0,
                   lines=0,glyphs=0,edited=0,nonidentity=0,incomplete_geometry=0)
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
