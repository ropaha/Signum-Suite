"""Profile repeated 889-byte regions between JPEG candidates and text groups."""
import argparse
import json
import struct
from collections import Counter
from pathlib import Path
from discover_groups import discover
from profile_file_header import read_header
from parse_lines import MAGIC

BASE=544
STRIDE=889

def regions(data):
    h=read_header(data)
    groups=discover(data)
    if not groups:
        return None
    stop=groups[0]["start"]-4
    j=data.find(b"\xff\xd8\xff",h["end"],stop)
    if j<0:
        return None
    e=data.rfind(b"\xff\xd9",j,stop)
    if e<j:
        return None
    start=e+2
    gap=stop-start
    if gap<BASE or (gap-BASE)%STRIDE:
        return None
    n=(gap-BASE)//STRIDE
    return data[start:stop],n

def add(profile,raw):
    for i,v in enumerate(raw):
        profile[i][v]+=1

def summarize(profile):
    return [{"offset":i,"distinct":len(c),"dominant":c.most_common(1)[0][0],
             "dominant_count":c.most_common(1)[0][1]}
            for i,c in enumerate(profile) if c]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,matched=0,errors=0)
    counts=Counter()
    # Test every possible split of the 544-byte base around the repeated region.
    # Align from both ends and compare byte stability across object positions.
    left=[Counter() for _ in range(BASE+STRIDE)]
    right=[Counter() for _ in range(BASE+STRIDE)]
    base=[Counter() for _ in range(BASE)]
    pairs=[Counter() for _ in range(STRIDE)]
    for f in files:
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC):
                continue
            totals["modern"]+=1
            result=regions(d)
            if result is None:
                continue
            raw,n=result
            totals["matched"]+=1
            counts[n]+=1
            if n==0:
                add(base,raw)
            else:
                add(left,raw[:BASE+STRIDE])
                add(right,raw[-BASE-STRIDE:])
            if n>=2:
                for i,(a,b) in enumerate(zip(raw[:STRIDE],raw[STRIDE:2*STRIDE])):
                    pairs[i][int(a==b)]+=1
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    # Compare zero-object base against both ends of nonzero-object regions.
    # A score is descriptive, not a proof of the split.
    def overlap(a,b):
        sa,sb=sum(a.values()),sum(b.values())
        return sum(v/sa*b.get(k,0)/sb for k,v in a.items()) if sa and sb else 0
    scores=[]
    if counts[0] and sum(v for k,v in counts.items() if k):
        for split in range(BASE+1):
            score=sum(overlap(base[i],left[i] if i<split else right[STRIDE+i]) for i in range(BASE))/BASE
            scores.append(dict(split=split,score=round(score,8)))
    report=dict(totals,repeat_counts=dict(counts),best_splits=sorted(scores,key=lambda x:-x["score"])[:20],
                base_profile=summarize(base),left_profile=summarize(left),right_profile=summarize(right),
                adjacent_repeat_equal=[dict(offset=i,equal=c[1],different=c[0]) for i,c in enumerate(pairs) if c])
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(dict(totals),dict(counts))
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
