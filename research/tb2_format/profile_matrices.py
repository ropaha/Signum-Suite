"""Profile the six observed Real48 transform fields in ABCD1114 glyphs."""
import argparse
import json
import math
from collections import Counter
from pathlib import Path
from parse_blocks import parse_blocks
from parse_lines import MAGIC

EPS = 1e-6
TRANSLATION_EPS = 0.001


def classify(matrix):
    a,b,c,d,x,y = matrix
    translated = max(abs(x),abs(y)) > TRANSLATION_EPS
    sx,sy = math.hypot(a,c),math.hypot(b,d)
    det = a*d-b*c
    if max(abs(a-1),abs(b),abs(c),abs(d-1)) <= EPS:
        kind = "translation_only" if translated else "identity"
    elif min(sx,sy) <= EPS or abs(det)/(sx*sy) <= EPS:
        kind = "singular_or_near_singular"
    elif abs(a*b+c*d)/(sx*sy) > EPS:
        kind = "nonorthogonal"
    elif det < 0:
        kind = "reflection_or_reflected_scale"
    elif max(abs(sx-1),abs(sy-1)) <= EPS:
        kind = "rotation"
    elif max(abs(b),abs(c)) <= EPS and a>0 and d>0:
        kind = "axis_scale"
    else:
        kind = "rotation_and_scale"
    return kind, translated, sx, sy, det, math.degrees(math.atan2(c,a))


def translation_bucket(value):
    for limit in (0, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, .001, .01, .1, 1, 10, 100, 1000, 10000):
        if value <= limit:
            return f"<= {limit:g}"
    return "> 10000"


def profile(paths):
    totals = Counter(files=0,modern=0,errors=0,lines=0,glyphs=0,translated=0,nonidentity=0)
    kinds,angles,flags,translations = Counter(),Counter(),Counter(),Counter()
    ranges = {}
    magnitudes = Counter()
    magnitudes_by_category = {}
    legacy_nonidentity = 0
    examples = {}
    for path in paths:
        totals["files"]+=1
        try:
            data=path.read_bytes()
            if not data.startswith(MAGIC):
                continue
            totals["modern"]+=1
            lines=parse_blocks(data)
        except (OSError,ValueError,OverflowError):
            totals["errors"]+=1
            continue
        totals["lines"]+=len(lines)
        for line in lines:
            for g in line["glyphs"]:
                totals["glyphs"]+=1
                m=g["matrix"]
                kind,t,sx,sy,det,angle=classify(m)
                magnitude = max(abs(m[4]),abs(m[5]))
                bucket = translation_bucket(magnitude)
                magnitudes[bucket] += 1
                magnitudes_by_category.setdefault(kind, Counter())[bucket] += 1
                legacy_nonidentity += any(abs(a-b)>1e-8 for a,b in zip(m,(1,0,0,1,0,0)))
                kinds[kind]+=1
                totals["translated"]+=t
                totals["nonidentity"]+=kind!="identity"
                if kind!="identity":
                    flags[f'{g["goptions"]:08X}']+=1
                    translations[kind]+=t
                    if len(examples.setdefault(kind,[]))<3:
                        examples[kind].append(dict(matrix=m,options=f'{g["goptions"]:08X}',edited=g["edited"]))
                if kind in ("rotation","rotation_and_scale"):
                    angles[str(round(angle))]+=1
                for key,v in zip(("a","b","c","d","x","y","sx","sy","det"),(*m,sx,sy,det)):
                    lo,hi=ranges.get(key,(v,v))
                    ranges[key]=[min(lo,v),max(hi,v)]
    return dict(totals=dict(totals),categories=dict(kinds),translated_by_category=dict(translations),
                rotation_angle_histogram=dict(angles),nonidentity_options=dict(flags),
                ranges=ranges,examples=examples,tolerance=EPS,
                translation_tolerance=TRANSLATION_EPS,
                translation_magnitude_histogram=dict(magnitudes),
                translation_magnitude_by_category={k:dict(v) for k,v in magnitudes_by_category.items()},
                legacy_nonidentity=legacy_nonidentity)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    report=profile(files)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    print(report["totals"])
    print(report["categories"])
    return int(bool(report["totals"]["errors"]))


if __name__=="__main__":
    raise SystemExit(main())
