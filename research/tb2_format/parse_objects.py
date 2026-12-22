"""Research-only resource reader for fixed 889-byte ABCD1114 records."""
import argparse,json,struct
from pathlib import Path,PureWindowsPath
from collections import Counter
from discover_groups import discover
from parse_lines import MAGIC,real48

SIZE=889
def read_object(data,p):
    if p<0 or p+SIZE>len(data): return None
    options,kind=struct.unpack_from("<II",data,p+36)
    n=data[p+57]
    if kind not in (1,2,3) or not n: return None
    name=data[p+58:p+58+n].decode("latin-1")
    if any(ord(c)<32 for c in name): return None
    path=PureWindowsPath(name)
    if path.suffix.lower() not in (".orn",".stn",".bau"): return None
    if kind==3 and path.suffix.lower()!=".bau": return None
    return dict(offset=p,kind=kind,options=options,path=name,
                matrix=[real48(data[p+i:p+i+6]) for i in range(0,36,6)])

def read_objects(data):
    groups=discover(data)
    if not groups: return None
    end=groups[0]["start"]-4
    objects=[]
    while end>=SIZE:
        obj=read_object(data,end-SIZE)
        if obj is None: break
        objects.append(obj)
        end-=SIZE
    if end<1 or data[end-1]!=len(objects): return None
    return list(reversed(objects))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--resources",required=True,type=Path)
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    catalog=Counter()
    for f in args.resources.rglob("*"):
        if f.is_file() and f.suffix.lower() in (".orn",".stn",".bau"):
            catalog[f.name.casefold()]+=1
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p])
                  if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),modern=0,validated=0,unresolved=0,objects=0,errors=0)
    kinds,extensions,folders,matches,counts=Counter(),Counter(),Counter(),Counter(),Counter()
    for f in files:
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC): continue
            totals["modern"]+=1
            objects=read_objects(d)
            if objects is None:
                totals["unresolved"]+=1
                continue
            totals["validated"]+=1
            counts[len(objects)]+=1
            for obj in objects:
                totals["objects"]+=1
                path=PureWindowsPath(obj["path"])
                kinds[obj["kind"]]+=1
                extensions[path.suffix.lower()]+=1
                folder=next((x.upper() for x in path.parts if x.upper() in ("ORN","STN","BAU")),"other")
                folders[folder]+=1
                n=catalog[path.name.casefold()]
                matches["missing" if not n else "unique_basename" if n==1 else "ambiguous_basename"]+=1
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals,catalog_basenames=len(catalog),object_counts=dict(counts),types=dict(kinds),
                extensions=dict(extensions),folders=dict(folders),catalog_matches=dict(matches))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(dict(totals))
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
