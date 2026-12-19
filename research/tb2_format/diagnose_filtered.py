"""Inspect filtered differences and observed Real48 ranges."""
import argparse
import json
from collections import Counter
from pathlib import Path
from compare_parsers import MAGIC, parse_lines, counter_lines
from audit_differences import audit, signature


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    report=dict(files=0,modern=0,errors=0,groups=Counter(),details=[],scale_ranges={})
    ranges={}
    for path in sorted(args.root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".tb2",".tbl"}:
            continue
        report["files"]+=1
        try:
            data=path.read_bytes()
            if not data.startswith(MAGIC):
                continue
            report["modern"]+=1
            old,_=counter_lines(data,"full")
            new=parse_lines(data)
            group,extra,missing=audit(old,new)
            report["groups"][group]+=1
            for line in new:
                for g in line["glyphs"]:
                    for k in ("scale_x","scale_y"):
                        v=abs(g[k])
                        r=ranges.setdefault(k,dict(min=v,max=v,negative=0,count=0))
                        r["min"]=min(r["min"],v)
                        r["max"]=max(r["max"],v)
                        r["negative"]+=g[k]<0
                        r["count"]+=1
            if group not in ("identical","no_text"):
                row=dict(id=report["modern"],group=group,
                         old_glyphs=sum(len(g) for _,g in old),
                         new_glyphs=sum(l["count"] for l in new),
                         extra=[dict(offset=l["offset"],**signature(l)) for l in extra],
                         missing=missing)
                if args.include_paths:
                    row["path"]=str(path.relative_to(args.root))
                report["details"].append(row)
        except Exception as exc:
            report["errors"]+=1
            report.setdefault("error_types",Counter())[type(exc).__name__]+=1
    report["scale_ranges"]=ranges
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="details"},indent=2))


if __name__=="__main__":
    main()
