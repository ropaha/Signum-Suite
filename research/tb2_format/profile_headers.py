"""Aggregate ABCD1114 line headers without exporting names or text."""
import argparse
import json
import struct
from collections import Counter
from pathlib import Path
from parse_blocks import parse_blocks
from parse_lines import MAGIC

# Offsets relative to the Pascal length byte, not the font text.
FIELDS = {"gap":(256,2),"height":(258,2),"length":(260,2),
          "width_percent":(262,2),"spacing_percent":(264,1),
          "flags":(265,1),"line_type":(285,1),"count":(286,1)}


def header(data,line):
    s=line["offset"]-1
    return data[s:s+287]


def values(raw):
    return {k:int.from_bytes(raw[p:p+n],"little") for k,(p,n) in FIELDS.items()}


def profile(paths):
    totals=Counter(files=0,modern=0,errors=0,lines=0,glyphs=0)
    positions=[Counter() for _ in range(31)]
    fields={k:Counter() for k in FIELDS}
    padding=Counter()
    gaps=Counter()
    tails=Counter()
    first_offsets=Counter()
    correlations=Counter()
    for path in paths:
        totals["files"]+=1
        try:
            data=path.read_bytes()
            if not data.startswith(MAGIC):
                continue
            totals["modern"]+=1
            lines=parse_blocks(data)
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
            continue
        totals["lines"]+=len(lines)
        if lines:
            first_offsets[lines[0]["offset"]-1]+=1
        for i,line in enumerate(lines):
            raw=header(data,line)
            v=values(raw)
            totals["glyphs"]+=len(line["glyphs"])
            padding["nonzero" if any(raw[1+raw[0]:256]) else "zero"]+=1
            for j,b in enumerate(raw[256:287]):
                positions[j][b]+=1
            for k,value in v.items():
                fields[k][value]+=1
            gs=line["glyphs"]
            correlations["count_matches"]+=v["count"]==len(gs)
            correlations["constant_vy"]+=len({g.get("vy") for g in gs})==1
            correlations["constant_zoom_x"]+=max(g["scale_x"] for g in gs)-min(g["scale_x"] for g in gs)<1e-6
            correlations["constant_zoom_y"]+=max(g["scale_y"] for g in gs)-min(g["scale_y"] for g in gs)<1e-6
            correlations["zoom_x_matches_height_width"]+=all(abs(g["scale_x"]-v["height"]*v["width_percent"]/4000)<1e-6 for g in gs)
            last=gs[-1]
            end=last["offset"]+49+(31 if last["edited"] else 0)
            if i+1<len(lines):
                gaps[lines[i+1]["offset"]-1-end]+=1
            else:
                tails[len(data)-end]+=1
    def compact(c):
        return dict(distinct=len(c),minimum=min(c,default=None),maximum=max(c,default=None),
                    top=[{"value":v,"count":n} for v,n in c.most_common(20)])
    return dict(totals=dict(totals),fields={k:compact(c) for k,c in fields.items()},
                fixed_header_bytes=[dict(offset=i+256,**compact(c)) for i,c in enumerate(positions)],
                font_padding=dict(padding),first_header_offsets=compact(first_offsets),
                interline_gaps=compact(gaps),final_tails=compact(tails),correlations=dict(correlations))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    report=profile(files)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"])
    return int(bool(report["totals"]["errors"]))


if __name__=="__main__":
    raise SystemExit(main())
