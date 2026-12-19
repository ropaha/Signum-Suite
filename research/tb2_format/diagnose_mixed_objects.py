"""Diagnostic inventory for mixed objects, including files without text groups."""
import argparse,json,re,struct
from collections import Counter
from pathlib import Path
from discover_groups import discover,empty_group
from parse_mixed_objects import mixed,variable,object_boundary,tail_value,incomplete_image,paired_offsets
from parse_objects import read_object,SIZE
from parse_lines import MAGIC

HEADER=b"\x00"*4+b"\xff"*4+b"\x78"+b"\x00"*23
TYPES=re.compile(rb"[\x01\x02\x03\x04\x0c\x0d\x0e]\x00\x00\x00")

def inventory(d,limit):
    found=[]
    for m in TYPES.finditer(d,40,limit):
        p=m.start()-40
        kind=d[m.start()]
        obj=read_object(d,p) if kind in (1,2,3) and p+SIZE<=limit else None
        if obj is None and kind in (1,2,4,12,13,14): obj=variable(d,p,limit)
        if obj:
            found.append((p,obj.get("end",p+SIZE),kind))
    return found

def empty_candidates(d):
    group=empty_group(d)
    return [dict(start=group["start"],end=group["end"],count=0)] if group else []

def inspect(d):
    reason,objects=mixed(d)
    groups=discover(d)
    empty=empty_candidates(d) if not groups or all(g["count"]==0 for g in groups) else []
    limit=object_boundary(d)
    if limit is None: limit=len(d)
    start=objects[0]["offset"] if objects else limit
    known={o["offset"] for o in objects}
    dims=Counter(o["identifier"] for o in objects if o["kind"]==14 and o["identifier"])
    texts=Counter(o["identifier"] for o in objects if o["kind"]==13 and o["identifier"])
    paired=paired_offsets(objects)
    links=[]
    for o in objects:
        if o["kind"] not in (13,14) or not o["identifier"]: continue
        ident=o["identifier"]
        if o["offset"] not in paired:
            links.append(dict(offset=o["offset"],kind=o["kind"],text_count=texts[ident],dim_count=dims[ident]))
    extra=[]
    if reason in ("counter_mismatch","zero_provisional","no_text_groups","ambiguous") or reason=="header_variant_provisional" or links:
        extra=[dict(offset=p,end=e,kind=k) for p,e,k in inventory(d,limit) if p not in known]
    return dict(reason=reason,parsed=len(objects),boundary=start,counter=d[start-1] if start else None,
                header_match=tail_value(d,start) is not None,
                extra=extra,links=links,empty_candidates=empty,
                header_tail=d[max(0,start-32):start].hex(),incomplete_image=incomplete_image(d) if reason=="incomplete_imagestn" else None)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,errors=0)
    reasons,extra_types,zero_counters,extra_by_reason=Counter(),Counter(),Counter(),Counter()
    details=[]
    empty_counts=Counter()
    header_tails=Counter()
    for i,f in enumerate(files):
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC): continue
            totals["modern"]+=1
            item=inspect(d)
            reason=item["reason"]
            reasons[reason]+=1
            if item["empty_candidates"]: empty_counts["recognized"]+=1
            elif reason=="incomplete_imagestn": empty_counts["incomplete_image"]+=1
            elif reason=="no_text_groups": empty_counts["unresolved"]+=1
            if reason=="header_variant_provisional": header_tails[item["header_tail"]]+=1
            if reason=="zero_provisional": zero_counters[str(item["counter"])]+=1
            extra_types.update(x["kind"] for x in item["extra"])
            if item["extra"]: extra_by_reason[reason]+=1
            if reason in ("counter_mismatch","no_text_groups","ambiguous","incomplete_imagestn") or item["extra"] or item["links"] or (reason=="zero_provisional" and item["counter"]!=0):
                item["file_id"]=i
                if args.include_paths: item["file"]=str(f)
                details.append(item)
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals,reasons=dict(reasons),extra_types=dict(extra_types),extra_files_by_reason=dict(extra_by_reason),zero_counters=dict(zero_counters),empty_groups=dict(empty_counts),alternative_header_tails=dict(header_tails),details=details)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(dict(totals),dict(reasons),dict(extra_types))
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
