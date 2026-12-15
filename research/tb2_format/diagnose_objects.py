"""Diagnose fixed resource records and resolve relative resource paths."""
import argparse,json,struct
from collections import Counter,defaultdict
from pathlib import Path,PureWindowsPath
from discover_groups import discover
from parse_objects import read_object,SIZE
from parse_lines import MAGIC

ROOTS=("ORN","STN","BAU")
def key(path):
    parts=PureWindowsPath(path).parts
    for i,x in enumerate(parts):
        if x.upper() in ROOTS:
            return "/".join(parts[i:]).casefold()
    return None

def catalog(root):
    paths=defaultdict(list)
    names=defaultdict(list)
    for folder in ROOTS:
        for f in (root/folder).rglob("*"):
            if f.is_file() and f.suffix.lower() in (".orn",".stn",".bau"):
                rel=f.relative_to(root).as_posix()
                paths[rel.casefold()].append(rel)
                names[f.name.casefold()].append(rel)
    return paths,names

def diagnose(data):
    groups=discover(data)
    if not groups: return "no_text_groups",[],{}
    end=groups[0]["start"]-4
    objects=[]
    while end>=SIZE:
        obj=read_object(data,end-SIZE)
        if obj is None: break
        objects.append(obj)
        end-=SIZE
    count=data[end-1] if end else None
    detail=dict(parsed=len(objects),counter=count)
    if end>=SIZE:
        p=end-SIZE
        detail.update(previous_kind=struct.unpack_from("<I",data,p+40)[0],
                      previous_options=struct.unpack_from("<I",data,p+36)[0],
                      previous_path_length=data[p+57])
    if count!=len(objects): return "counter_mismatch",objects,detail
    return ("zero_provisional" if not objects else "validated"),objects,detail

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--resources",required=True,type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    paths,names=catalog(args.resources)
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,errors=0)
    reasons,matches,zero_previous=Counter(),Counter(),Counter()
    unresolved=[]; missing=[]
    for i,f in enumerate(files):
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC): continue
            totals["modern"]+=1
            reason,objects,detail=diagnose(d)
            reasons[reason]+=1
            ident={"file_id":i}
            if args.include_paths: ident["file"]=str(f)
            if reason=="zero_provisional":
                zero_previous[str(detail.get("previous_kind"))]+=1
            if reason in ("counter_mismatch","no_text_groups"):
                unresolved.append(dict(ident,reason=reason,**detail))
            for obj in objects:
                k=key(obj["path"])
                exact=paths.get(k,[])
                fallback=names.get(PureWindowsPath(obj["path"]).name.casefold(),[])
                status=("relative_unique" if len(exact)==1 else "relative_ambiguous" if exact else
                        "basename_unique" if len(fallback)==1 else "basename_ambiguous" if fallback else "missing")
                matches[status]+=1
                if status=="missing":
                    item=dict(ident,offset=obj["offset"],kind=obj["kind"],provisional=reason!="validated")
                    if args.include_paths: item["resource"]=obj["path"]
                    missing.append(item)
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals,reasons=dict(reasons),catalog_paths=len(paths),catalog_basenames=len(names),
                matches=dict(matches),zero_previous_kind=dict(zero_previous),unresolved=unresolved,missing=missing)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(dict(totals),dict(reasons),dict(matches))
    return int(bool(totals["errors"]))
if __name__=="__main__":
    raise SystemExit(main())
