"""V17: read objects from the sequential header without a reverse boundary."""
import argparse
import json
import struct
from collections import Counter
from pathlib import Path
from parse_lines import MAGIC
from parse_objects import read_object, SIZE
from parse_mixed_objects import variable, mixed, object_boundary, incomplete_image
from profile_sequential_header import sequential_header

def counted_objects(d):
    h=sequential_header(d)
    p=h["start"]
    objects=[]
    for i in range(h["count"]):
        choices=[]
        fixed=read_object(d,p)
        if fixed:
            choices.append(dict(fixed,end=p+SIZE))
        obj=variable(d,p,len(d))
        if obj:
            choices.append(obj)
        if len(choices)!=1:
            return h,objects,p,"ambiguous" if choices else "unreadable"
        obj=choices[0]
        if not p<obj["end"]<=len(d):
            return h,objects,p,"invalid_end"
        objects.append(obj)
        p=obj["end"]
    return h,objects,p,"complete"

def signature(objects):
    return [(o["offset"],o.get("end",o["offset"]+SIZE),o["kind"]) for o in objects]

def validate(d):
    # The forward pass completes before the reverse reference is consulted.
    h,objects,end,status=counted_objects(d)
    reason,reference=mixed(d)
    boundary=object_boundary(d)
    expected_start=reference[0]["offset"] if reference else boundary
    if status=="complete":
        result=("equal" if boundary is not None and end==boundary
                and h["start"]==expected_start and signature(objects)==signature(reference)
                else "different")
    else:
        fragment=incomplete_image(d) if reason=="incomplete_imagestn" else None
        result=("confirmed_incomplete" if status=="unreadable" and fragment
                and fragment["offset"]==end==h["start"]
                and fragment["stored_count"]==h["count"] and not objects
                else status)
    return dict(reason=reason,status=status,result=result,start=h["start"],
                count=h["count"],parsed=len(objects),end=end,
                reference_start=expected_start,reference_end=boundary,
                reference_count=len(reference),next_bytes=d[end:end+16].hex(),
                objects=signature(objects),reference=signature(reference))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,errors=0,objects=0)
    validation=Counter()
    details=[]
    for i,f in enumerate(files):
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC):
                continue
            totals["modern"]+=1
            row=validate(d)
            totals["objects"]+=row["parsed"]
            validation[row["reason"]+":"+row["result"]]+=1
            if row["result"]=="equal":
                continue
        except (OSError,ValueError,struct.error) as exc:
            totals["errors"]+=1
            row=dict(result="error",error=str(exc))
        row["file_id"]=i
        if args.include_paths:
            row["file"]=str(f)
        details.append(row)
    report=dict(totals=dict(totals),validation=dict(validation),details=details)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"],report["validation"])
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
