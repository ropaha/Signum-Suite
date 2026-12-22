"""Research V16: sequential resource-path header hypothesis."""
import argparse
import json
import struct
from collections import Counter
from pathlib import Path
from parse_lines import MAGIC
from profile_file_header import read_header
from profile_forward_headers import forward
from parse_mixed_objects import mixed, object_boundary
from parse_objects import SIZE

def sequential_header(d):
    h=read_header(d)
    p=h["end"]+334
    paths=[]
    for _ in range(3):
        if p+4>len(d): raise ValueError("truncated path length")
        n=struct.unpack_from("<I",d,p)[0]
        p+=4
        if n>4096 or p+n>len(d): raise ValueError("invalid path length")
        raw=d[p:p+n]
        if any(c<32 for c in raw): raise ValueError("invalid path bytes")
        paths.append(raw.decode("latin-1"))
        p+=n
    p+=185
    if p>=len(d): raise ValueError("missing object counter")
    return dict(start=p+1,count=d[p],paths=paths)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,errors=0)
    outcomes=Counter()
    details=[]
    for i,f in enumerate(files):
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC): continue
            totals["modern"]+=1
            reason,objects=mixed(d)
            stop=object_boundary(d)
            expected=objects[0]["offset"] if objects else stop
            row=dict(file_id=i,reason=reason,expected_start=expected,expected_count=len(objects),stop=stop)
            try:
                h=sequential_header(d)
                row.update(h)
                if stop is None:
                    status="without_boundary"
                elif h["start"]>stop:
                    status="past_boundary"
                else:
                    chain=forward(d,h["start"],stop)
                    signature=[(o["offset"],o.get("end",o["offset"]+SIZE),o["kind"]) for o in objects]
                    if chain is None: status="invalid_chain"
                    elif len(chain)!=h["count"]: status="counter_mismatch"
                    elif h["start"]!=expected or chain!=signature: status="different"
                    else: status="equal"
            except ValueError as exc:
                status="header_rejected"
                row["error"]=str(exc)
            outcomes[reason+":"+status]+=1
            if status!="equal":
                row["status"]=status
                if args.include_paths: row["file"]=str(f)
                else: row.pop("paths",None)
                details.append(row)
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals=dict(totals),validation=dict(outcomes),details=details)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"],report["validation"])
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
