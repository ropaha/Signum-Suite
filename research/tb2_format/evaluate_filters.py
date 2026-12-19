"""Evaluate independent candidate filters without changing either parser."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time
from compare_parsers import MAGIC, parse_lines, counter_lines, classify
from tb2.jpeg_fast import jpeg_ranges


def font_key(name):
    return name.replace("\\","/").rsplit("/",1)[-1].casefold()


def flags(line, spans, fonts):
    start=line["offset"]-1
    end=line["glyphs"][-1]["offset"]+13
    jpeg=any(start<b and end>a for a,b in spans)
    known=font_key(line["font"]) in fonts
    geometry=all(0.001<=abs(g[k])<=100 for g in line["glyphs"]
                 for k in ("scale_x","scale_y"))
    return (not jpeg, known, geometry)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("--fonts",required=True,type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    if not args.fonts.is_dir():
        ap.error("Font directory does not exist")
    fonts={p.stem.casefold() for p in args.fonts.rglob("*")
           if p.is_file() and p.suffix.lower() in {".fnt",".fn2",".fn3"}}
    if not fonts:
        ap.error("No font resources found")
    masks=list(product((False,True),repeat=3))
    names=("jpeg","font","geometry")
    keys={m:"+".join(n for n,v in zip(names,m) if v) or "baseline" for m in masks}
    stats={k:Counter() for k in keys.values()}
    patterns=Counter()
    unknown=Counter()
    report=dict(files=0,modern=0,errors=0,font_names=len(fonts))
    start=time.monotonic()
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
            a=b"".join(bytes(g) for _,g in old)
            spans=jpeg_ranges(data)
            rows=[(line,flags(line,spans,fonts)) for line in parse_lines(data, geometry=False)]
            for line,f in rows:
                patterns["".join(str(int(v)) for v in f)]+=1
                if not f[1] and f[0] and f[2]:
                    unknown[line["font"]]+=1
            for mask in masks:
                selected=[line for line,f in rows if all(not m or v for m,v in zip(mask,f))]
                b=bytes(g["code"] for line in selected for g in line["glyphs"])
                c=stats[keys[mask]]
                c[classify(a,b)]+=1
                c["lines"]+=len(selected)
                c["glyphs"]+=len(b)
                c["nonspace"]+=sum(x!=250 for x in b)
                c["no_structure_but_old"]+=bool(a and not b)
        except Exception as exc:
            report["errors"]+=1
            report.setdefault("error_types",Counter())[type(exc).__name__]+=1
    report.update(results=stats,patterns=patterns,unknown_plausible_fonts=unknown,
                  seconds=round(time.monotonic()-start,2))
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="unknown_plausible_fonts"},indent=2))


if __name__=="__main__":
    main()
