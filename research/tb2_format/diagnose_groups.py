"""Diagnose group anchors and line Y differences without changing the parser."""
import argparse
import json
import math
import struct
from collections import Counter
from pathlib import Path
from parse_groups import read_group, read_line
from parse_blocks import parse_blocks, signature
from parse_lines import MAGIC


def anchor(data,start):
    if start<0 or start+129>len(data):
        return dict(reason="bounds",start=start)
    m=struct.unpack_from("<16d",data,start)
    count=data[start+128]
    result=dict(start=start,count=count,matrix=[x if math.isfinite(x) else str(x) for x in m])
    if not count:
        result["reason"]="zero_count"
    elif not all(math.isfinite(x) for x in m):
        result["reason"]="nonfinite_matrix"
    elif any(abs(m[i])>1e-8 for i in (3,7,11)) or abs(m[15]-1)>1e-8:
        result["reason"]="matrix_constraint"
    else:
        result["reason"]="line_failure"
    pos=start+129
    result["walked_lines"]=0
    for _ in range(count):
        line=read_line(data,pos)
        if line is None:
            result["failed_line_offset"]=pos
            break
        _,pos=line
        result["walked_lines"]+=1
    return result


def classify_y(line):
    delta=[g["vy"]-line["vy"] for g in line["glyphs"] if "vy" in g]
    if len(delta)!=line["count"]:
        return "missing_geometry",delta
    if not any(delta):
        return "equal",delta
    if len(set(delta))==1:
        return "uniform_offset",delta
    if not all(delta):
        return "partial_offset",delta
    return "varying_offset",delta


def diagnose(data):
    reference=parse_blocks(data)
    groups=[]
    failures=[]
    end=-1
    for line in reference:
        start=line["offset"]-1
        if start<end:
            continue
        group=read_group(data,start-129)
        if group is None:
            failures.append(anchor(data,start-129))
            continue
        groups.append(group)
        end=group["end"]
    lines=[l for g in groups for l in g["lines"]]
    return reference,lines,failures


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,equal=0,different=0,errors=0)
    reasons=Counter()
    categories=Counter()
    deltas=Counter()
    examples={}
    differences=[]
    for f in files:
        try:
            data=f.read_bytes()
            if not data.startswith(MAGIC):
                continue
            totals["modern"]+=1
            reference,lines,failures=diagnose(data)
            equal=signature(reference)==signature(lines)
            totals["equal" if equal else "different"]+=1
            reasons.update(a["reason"] for a in failures)
            if not equal or failures:
                row=dict(file_id=totals["modern"],reference_lines=len(reference),
                         parsed_lines=len(lines),anchors=failures,
                         missing_offsets=sorted({l["offset"] for l in reference}-{l["offset"] for l in lines}))
                if args.include_paths:
                    row["path"]=next((str(f.relative_to(p)) for p in args.paths if p.is_dir() and f.is_relative_to(p)),f.name)
                differences.append(row)
            for line in lines:
                kind,delta=classify_y(line)
                categories[kind]+=1
                deltas.update(d for d in delta if d)
                if kind!="equal" and len(examples.setdefault(kind,[]))<5:
                    examples[kind].append(dict(line_offset=line["offset"],header_y=line["vy"],deltas=delta))
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals=dict(totals),anchor_reasons=dict(reasons),differences=differences,
                vy_categories=dict(categories),vy_delta_top=deltas.most_common(30),
                vy_delta_range=[min(deltas,default=0),max(deltas,default=0)],vy_examples=examples)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    print(report["totals"],report["anchor_reasons"],report["vy_categories"])


if __name__=="__main__":
    main()
