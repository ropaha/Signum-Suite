"""V4 validation: align glyphs, inspect additional records and font assignments."""
import argparse
from collections import Counter
from difflib import SequenceMatcher
import json
from pathlib import Path
from compare_parsers import MAGIC, parse_lines, counter_lines, classify
from tb2.jpeg_fast import jpeg_ranges

def norm(font):
    return font.replace("/", "\\").casefold()

def align(old,new):
    a=[(c,f) for f,g in old for c in g]
    b=[(g,l) for l in new for g in l["glyphs"]]
    extra=[]; missing=0; fonts=Counter()
    for op,i,j,k,m in SequenceMatcher(None,[c for c,f in a],[g["code"] for g,l in b],autojunk=False).get_opcodes():
        if op=="equal":
            for (_,f),(g,l) in zip(a[i:j],b[k:m]):
                if norm(f)!=norm(l["font"]):
                    fonts[(f,l["font"])]+=1
        else:
            missing+=j-i
            extra.extend(b[k:m])
    return extra,missing,fonts

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    report=dict(files=0,modern=0,errors=0,categories=Counter(),extra=Counter(),digi_lengths=Counter(),font_pairs={},details=[])
    pairs=Counter()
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
            a=bytes(c for _,g in old for c in g)
            b=bytes(g["code"] for l in new for g in l["glyphs"])
            category=classify(a,b)
            report["categories"][category]+=1
            extra,missing,fonts=align(old,new)
            pairs.update(fonts)
            spans=jpeg_ranges(data)
            for l in new:
                for g in l["glyphs"]:
                    if g.get("edited"):
                        report["digi_lengths"][g["offset"]-g["record_offset"]]+=1
            rows={}
            for g,l in extra:
                key=l["offset"]
                row=rows.setdefault(key,dict(offset=key,font=l["font"],line_count=l["count"],extra=0,digi=0,jpeg=0))
                row["extra"]+=1
                row["digi"]+=bool(g.get("edited"))
                overlap=any(x<g["offset"]+13 and y>g.get("record_offset",g["offset"]) for x,y in spans)
                row["jpeg"]+=overlap
                report["extra"]["glyphs"]+=1
                report["extra"]["digi"]+=bool(g.get("edited"))
                report["extra"]["jpeg"]+=overlap
                report["extra"]["nonspace"]+=g["code"]!=250
            if category not in ("identical","no_text") or fonts:
                detail=dict(id=report["modern"],category=category,net=len(b)-len(a),alignment_missing=missing,extra_lines=list(rows.values()),font_pairs=[dict(old=f,new=n,glyphs=c) for (f,n),c in fonts.items()])
                if args.include_paths:
                    detail["path"]=str(path.relative_to(args.root))
                report["details"].append(detail)
        except Exception as exc:
            report["errors"]+=1
            report.setdefault("error_types",Counter())[type(exc).__name__]+=1
    report["font_pairs"]=[dict(old=f,new=n,glyphs=c) for (f,n),c in pairs.most_common()]
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="details"},indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
