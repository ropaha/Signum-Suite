"""V19: compatibility probe only; never modify original files."""
import argparse
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path
from parse_lines import MAGIC
from profile_file_header import read_header
from profile_sequential_header import sequential_header
from profile_counted_objects import counted_objects
from profile_counted_groups import counted_groups, group_signature
from discover_groups import discover

def probe(d):
    # Only the in-memory version marker is substituted, not any payload bytes.
    d=MAGIC+d[4:]
    row={}
    try:
        h=read_header(d)
        row["base_end"]=h["end"]
    except (ValueError,struct.error):
        return "base_header_rejected",row
    try:
        h=sequential_header(d)
        row.update(start=h["start"],count=h["count"])
    except (ValueError,struct.error):
        return "variable_header_rejected",row
    h,objects,p,status=counted_objects(d)
    row.update(parsed_objects=len(objects),object_end=p)
    if status!="complete":
        return "object_"+status,row
    count,groups,end,status=counted_groups(d,p)
    row.update(group_count=count,parsed_groups=len(groups),group_end=end)
    if status!="complete":
        return "group_"+status,row
    reference=discover(d)
    row["reference_groups"]=len(reference)
    row["lines"]=sum(len(g["lines"]) for g in groups)
    row["glyphs"]=sum(l["count"] for g in groups for l in g["lines"])
    return ("equal" if group_signature(groups)==group_signature(reference)
            else "different"),row

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),errors=0)
    versions=Counter()
    outcomes=defaultdict(Counter)
    samples=defaultdict(list)
    for f in files:
        try:
            with f.open("rb") as stream:
                marker=stream.read(4)
                version=marker[::-1].hex().upper()
                versions[version]+=1
                if marker==MAGIC:
                    continue
                if len(marker)!=4 or marker[2:]!=MAGIC[2:]:
                    continue
                d=marker+stream.read()
            totals["probed"]+=1
            status,row=probe(d)
            outcomes[version][status]+=1
            key=version+":"+status
            if len(samples[key])<5:
                row["size"]=len(d)
                if args.include_paths:
                    row["file"]=str(f)
                samples[key].append(row)
        except (OSError,ValueError,struct.error) as exc:
            totals["errors"]+=1
            if len(samples["errors"])<5:
                row=dict(error=str(exc))
                if args.include_paths:
                    row["file"]=str(f)
                samples["errors"].append(row)
    report=dict(totals=dict(totals),versions=dict(versions),
                outcomes={k:dict(v) for k,v in outcomes.items()},samples=dict(samples))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"],report["versions"],report["outcomes"])
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
