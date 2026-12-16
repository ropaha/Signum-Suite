"""Research-only profile of forward header anchors against V9 boundaries."""
import argparse,json,struct
from collections import Counter,defaultdict
from pathlib import Path
from parse_lines import MAGIC
from profile_file_header import read_header
from parse_mixed_objects import mixed,object_boundary,tail_value,variable
from parse_objects import read_object,SIZE

def anchors(d,h,stop):
    yield "header_end",h["end"]
    j=d.find(b"\xff\xd8\xff",h["end"],stop)
    if j>=0:
        e=d.find(b"\xff\xd9",j+3,stop)
        if e>=0: yield "first_jpeg_eoi",e+2
    # Candidate length-prefixed JPEG: verify declared length and both signatures.
    if j>=h["end"]+4:
        n=struct.unpack_from("<I",d,j-4)[0]
        if n>=4 and j+n<=stop and d[j+n-2:j+n]==b"\xff\xd9":
            yield "length_prefixed_jpeg",j+n

def forward(d,start,limit):
    objects=[]
    p=start
    while p<limit:
        choices=[]
        fixed=read_object(d,p) if p+SIZE<=limit else None
        if fixed: choices.append((p+SIZE,fixed["kind"]))
        obj=variable(d,p,limit)
        if obj: choices.append((obj["end"],obj["kind"]))
        if len(choices)!=1: return None
        end,kind=choices[0]
        if end<=p: return None
        objects.append((p,end,kind))
        p=end
    return objects if p==limit else None

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,errors=0)
    profiles=defaultdict(Counter)
    rows=[]
    for i,f in enumerate(files):
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC): continue
            totals["modern"]+=1
            h=read_header(d)
            reason,objects=mixed(d)
            stop=object_boundary(d)
            if stop is None:
                totals["without_boundary"]+=1
                continue
            start=objects[0]["offset"] if objects else stop
            a=dict(anchors(d,h,stop))
            for name,pos in a.items():
                profiles[(reason,name)][start-pos]+=1
            row=dict(file_id=i,reason=reason,start=start,stop=stop,count=len(objects),
                     anchors=a,header_end=h["end"],counter=d[start-1] if start else None,
                     tail_match=tail_value(d,start) is not None,
                     signature=[(o["offset"],o.get("end",o["offset"]+SIZE),o["kind"]) for o in objects])
            if args.include_paths: row["file"]=str(f)
            rows.append(row)
        except (OSError,ValueError,struct.error): totals["errors"]+=1
    # Learn offsets from even-index confirmed nonempty records only.
    learned=defaultdict(Counter)
    for row in rows:
        if row["reason"]=="count_match" and row["file_id"]%2==0:
            for name,pos in row["anchors"].items():
                learned[name][row["start"]-pos]+=1
    rules={name:[offset for offset,n in counts.most_common(12) if n>=2] for name,counts in learned.items()}
    outcomes=defaultdict(Counter)
    details=[]
    for row in rows:
        if row["reason"]=="count_match" and row["file_id"]%2==0: continue
        candidates={pos+offset for name,pos in row["anchors"].items() for offset in rules.get(name,[]) if row["header_end"]<pos+offset<=row["stop"]}
        try:
            d=files[row["file_id"]].read_bytes()
            valid=[]
            for p in sorted(candidates):
                chain=forward(d,p,row["stop"])
                if chain is not None and d[p-1]==len(chain): valid.append((p,chain))
            status="ambiguous" if len(valid)>1 else "no_match" if not valid else "equal" if valid[0][0]==row["start"] and valid[0][1]==row["signature"] else "different"
            outcomes[row["reason"]][status]+=1
            if row["reason"]!="count_match" or status!="equal":
                item={k:v for k,v in row.items() if k!="signature"}
                item.update(status=status,valid_starts=[p for p,_ in valid])
                details.append(item)
        except (OSError,ValueError,struct.error): totals["errors"]+=1
    report=dict(totals,profiles={reason+":"+name:dict(c) for (reason,name),c in profiles.items()},
                learned_rules=rules,validation={k:dict(v) for k,v in outcomes.items()},details=details)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(dict(totals),report["validation"])
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
