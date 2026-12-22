"""V18: read counted text groups at the independently calculated object end."""
import argparse
import json
import struct
from collections import Counter
from pathlib import Path
from parse_lines import MAGIC
from parse_groups import read_group
from discover_groups import discover, IDENTITY
from parse_blocks import signature
from profile_counted_objects import counted_objects

def counted_groups(d,p):
    if p+4>len(d):
        return None,[],p,"missing_count"
    count=struct.unpack_from("<I",d,p)[0]
    p+=4
    groups=[]
    if count>10000 or count>(len(d)-p)//129:
        return count,groups,p,"invalid_count"
    for _ in range(count):
        group=read_group(d,p)
        if group is None and p+129<=len(d):
            matrix=struct.unpack_from("<16d",d,p)
            if matrix==IDENTITY and d[p+128]==0:
                group=dict(start=p,end=p+129,matrix=matrix,count=0,lines=[])
        if group is None:
            return count,groups,p,"unreadable_group"
        groups.append(group)
        p=group["end"]
    return count,groups,p,"complete"

def group_signature(groups):
    return [(g["start"],g["end"],g["matrix"],g["count"],signature(g["lines"])) for g in groups]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,errors=0,groups=0,lines=0,glyphs=0)
    validation=Counter()
    counts=Counter()
    suffixes=Counter()
    details=[]
    for i,f in enumerate(files):
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC):
                continue
            totals["modern"]+=1
            h,objects,p,status=counted_objects(d)
            if status!="complete":
                result="object_"+status
                row=dict(object_end=p,object_count=h["count"],parsed_objects=len(objects))
            else:
                count,groups,end,status=counted_groups(d,p)
                reference=discover(d)
                result=("equal" if group_signature(groups)==group_signature(reference)
                        else "different") if status=="complete" else status
                lines=[line for g in groups for line in g["lines"]]
                totals.update(groups=len(groups),lines=len(lines),glyphs=sum(l["count"] for l in lines))
                if status=="complete":
                    counts[str(count)]+=1
                    suffixes[d[end:end+5].hex()]+=1
                row=dict(object_end=p,count=count,parsed_groups=len(groups),
                         group_end=end,reference_groups=len(reference),
                         positions=[[g["start"],g["end"]] for g in groups],
                         reference_positions=[[g["start"],g["end"]] for g in reference],
                         next_bytes=d[end:end+16].hex())
            validation[result]+=1
            if result=="equal":
                continue
        except (OSError,ValueError,struct.error) as exc:
            totals["errors"]+=1
            result="error"
            row=dict(error=str(exc))
        row.update(file_id=i,result=result)
        if args.include_paths:
            row["file"]=str(f)
        details.append(row)
    report=dict(totals=dict(totals),validation=dict(validation),group_counts=dict(counts),
                suffix_prefixes=dict(suffixes),details=details)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"],report["validation"])
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
