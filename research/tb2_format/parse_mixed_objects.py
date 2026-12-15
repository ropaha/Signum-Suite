"""Research-only mixed object reader; never changes source files."""
import argparse,json,re,struct
from collections import Counter
from pathlib import Path,PureWindowsPath
from discover_groups import discover
from parse_objects import read_object,SIZE
from diagnose_objects import catalog,key
from parse_lines import MAGIC

def u32(d,p):
    return struct.unpack_from("<I",d,p)[0]

def string(d,p,limit):
    if p+4>limit: raise ValueError("truncated string")
    n=u32(d,p)
    if n>limit-p-4: raise ValueError("string length")
    return d[p+4:p+4+n],p+4+n

def variable(d,p,limit):
    if p<0 or p+77>limit: return None
    options,kind=struct.unpack_from("<II",d,p+36)
    if kind not in (13,14): return None
    n=u32(d,p+69)
    if not n or n%5: return None
    q=p+77+n
    if q+832>limit: return None
    name=b"\\x04TEXT" if kind==13 else b"\\x03DIM"
    if not d.startswith(name,q): return None
    if d[q+804:q+812]!=b"\\xff"*4+b"\\x78\\x00\\x00\\x00": return None
    try:
        obj=dict(offset=p,kind=kind,options=options,contours=n//5)
        if kind==13:
            font,t=string(d,q+832,limit)
            if not font or t+2>limit: return None
            obj["font"]=font.decode("cp850")
            obj["font_field"]=struct.unpack_from("<H",d,t)[0]
            raw,t=string(d,t+2,limit)
            obj["text"]=raw.decode("cp850")
        else:
            t=q+867
        ident,t=string(d,t,limit)
        if ident and not re.fullmatch(rb"[0-9]{4}_[0-9]{2}_[0-9]{2} [0-9]{2}_[0-9]{2}_[0-9]{2}_[0-9]{3}",ident): return None
        obj.update(identifier=ident.decode("ascii"),end=t)
        return obj
    except (ValueError,struct.error): return None

def mixed(d):
    groups=discover(d)
    if not groups: return "no_text_groups",[]
    end=groups[0]["start"]-4
    candidates={}
    for m in re.finditer(rb"[\\x0d\\x0e]\\x00\\x00\\x00",d,):
        p=m.start()-40
        if p>=end: break
        if p<0: continue
        obj=variable(d,p,end)
        if obj: candidates.setdefault(obj["end"],[]).append(obj)
    objects=[]
    while end>0:
        choices=list(candidates.get(end,[]))
        fixed=read_object(d,end-SIZE)
        if fixed: choices.append(fixed)
        if len(choices)>1: return "ambiguous",list(reversed(objects))
        if not choices: break
        obj=choices[0]
        objects.append(obj)
        end=obj["offset"]
    objects.reverse()
    if not objects: return "zero_provisional",objects
    if end and d[end-1]==len(objects): return "count_match",objects
    if end>=28 and d[end-28:end]==b"\\x00"*4+b"\\xff"*4+b"\\x78"+b"\\x00"*19:
        return "header_variant_provisional",objects
    return "counter_mismatch",objects

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--resources",required=True,type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    paths,names=catalog(args.resources)
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,errors=0)
    reasons,kinds,matches,texts=Counter(),Counter(),Counter(),Counter()
    for f in files:
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC): continue
            totals["modern"]+=1
            reason,objects=mixed(d)
            reasons[reason]+=1
            dims=Counter(o["identifier"] for o in objects if o["kind"]==14 and o["identifier"])
            for o in objects:
                kinds[o["kind"]]+=1
                if o["kind"]==13:
                    ident=o["identifier"]
                    texts["paired" if ident and dims[ident]==1 else "standalone" if not ident else "unresolved_link"]+=1
                if "path" in o:
                    exact=paths.get(key(o["path"]),[])
                    fallback=names.get(PureWindowsPath(o["path"]).name.casefold(),[])
                    matches["relative_unique" if len(exact)==1 else "relative_ambiguous" if exact else "basename_unique" if len(fallback)==1 else "basename_ambiguous" if fallback else "missing"]+=1
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals,reasons=dict(reasons),types=dict(kinds),text_objects=dict(texts),resource_matches=dict(matches))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report)
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
