"""Audit V2 differences without exporting customer text."""
import argparse
from collections import Counter
from difflib import SequenceMatcher
import json
from pathlib import Path
import time
from compare_parsers import MAGIC, parse_lines, counter_lines, classify


def codes(line):
    return bytes(g["code"] for g in line["glyphs"])


def audit(old, new):
    a = [bytes(g) for _, g in old]
    b = [codes(line) for line in new]
    category = classify(b"".join(a), b"".join(b))
    group = "new_text" if category == "more" and not any(a) else category
    extra, missing = [], []
    for op,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if op != "equal":
            extra.extend(new[k:l])
            missing.extend(dict(font=f,count=len(g)) for f,g in old[i:j])
    return group, extra, missing


def signature(line):
    g = line["glyphs"]
    return dict(font=line["font"], count=len(g), height=line["height"],
                width=line["width_percent"], spacing=line["spacing_percent"],
                flags=line["flags"], length=line["length"],
                all_space=all(x["code"]==250 for x in g),
                non_ascii=sum(x["code"]>=127 and x["code"]!=250 for x in g),
                zero_scale=sum(x["scale_x"]==0 or x["scale_y"]==0 for x in g),
                extreme_scale=sum(abs(x["scale_x"])>100 or abs(x["scale_y"])>100 for x in g))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args = ap.parse_args()
    start=time.monotonic()
    report=dict(files=0,modern=0,errors=0,groups={},details=[])
    groups={}
    for path in sorted(args.root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".tb2",".tbl"}:
            continue
        report["files"]+=1
        try:
            data=path.read_bytes()
            if not data.startswith(MAGIC):
                continue
            report["modern"]+=1
            old,warnings=counter_lines(data,"full")
            new=parse_lines(data)
            group,extra,missing=audit(old,new)
            stats=groups.setdefault(group,dict(files=0,extra_lines=0,missing_lines=0,
                extra_fonts=Counter(),extra_counts=Counter(),extra_flags=Counter(),
                suspicious=Counter(),samples={}))
            stats["files"]+=1
            if group in ("identical","no_text"):
                continue
            stats["extra_lines"]+=len(extra)
            stats["missing_lines"]+=len(missing)
            rows=[signature(line) for line in extra]
            for row in rows:
                stats["extra_fonts"][row["font"]]+=1
                stats["extra_counts"][row["count"]]+=1
                stats["extra_flags"][row["flags"]]+=1
                for key in ("all_space","non_ascii","zero_scale","extreme_scale"):
                    if row[key]:
                        stats["suspicious"][key]+=1
            detail=dict(id=report["modern"],group=group,old_lines=len(old),
                new_lines=len(new),old_glyphs=sum(len(g) for _,g in old),
                new_glyphs=sum(len(g["glyphs"]) for g in new),
                warnings=len(warnings),extra=rows,missing=missing)
            if args.include_paths:
                detail["path"]=str(path.relative_to(args.root))
            report["details"].append(detail)
            for row in rows:
                stats["samples"].setdefault(row["font"],detail["id"])
        except Exception as exc:
            report["errors"]+=1
            report.setdefault("error_types",[]).append(type(exc).__name__)
    report["groups"]=groups
    report["seconds"]=round(time.monotonic()-start,2)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="details"},indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
