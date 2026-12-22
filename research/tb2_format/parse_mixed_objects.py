"""Research-only mixed object reader; never changes source files."""
import argparse,json,re,struct,math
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

def tail_value(d,end):
    if end<32 or end>len(d): return None
    t=d[end-32:end]
    if t[:12]!=bytes(4)+b"\xff"*4+b"\x78"+bytes(3) or t[20:]!=bytes(12): return None
    value=struct.unpack_from("<d",t,12)[0]
    return value if math.isfinite(value) else None

def preview_boundary(d):
    # Zero group count followed by the observed BMP preview and 196-byte trailer.
    for m in re.finditer(rb"\x00{8}\x01BM",d):
        p=m.end()-2
        if p+54>len(d): continue
        size=u32(d,p+2)
        if size>=54 and p+size+196==len(d) and u32(d,p+14)==40:
            return p-9
    return None

def object_boundary(d):
    groups=discover(d)
    return groups[0]["start"]-4 if groups else preview_boundary(d)

def motion_photo_size(d,start,end):
    # Require explicit XMP metadata, a JPEG EOI at the declared video boundary,
    # and a complete sequence of bounded ISO BMFF top-level boxes.
    head=d[start:min(end,start+262144)]
    if not re.search(rb'GCamera:MotionPhoto="1"',head): return None
    lengths=re.findall(rb'<rdf:li\b[^>]*>[\s\S]*?</rdf:li>',head)
    sizes=[]
    for item in lengths:
        if b'Item:Semantic="MotionPhoto"' not in item: continue
        if b'Item:Mime="video/mp4"' not in item: continue
        m=re.search(rb'Item:Length="([0-9]{1,12})"',item)
        if m: sizes.append(int(m.group(1)))
    if len(sizes)!=1: return None
    size=sizes[0]
    p=end-size
    if size<24 or p<start+4 or d[p-2:p]!=b"\xff\xd9": return None
    kinds=[]
    while p<end:
        if p+8>end: return None
        n,kind=struct.unpack_from(">I4s",d,p)
        header=8
        if n==1:
            if p+16>end: return None
            n=struct.unpack_from(">Q",d,p+8)[0]
            header=16
        if n<header or n>end-p: return None
        if not kinds and (kind!=b"ftyp" or n<header+8): return None
        kinds.append(kind)
        p+=n
    return size if b"mdat" in kinds and b"moov" in kinds else None

def legacy_bmp_size(d,p,limit):
    if p+54>limit or d[p:p+2]!=b"BM": return None
    size=u32(d,p+2)
    if size<54 or size>limit-p or u32(d,p+14)!=40: return None
    if d[p+6:p+10]!=bytes(4) or u32(d,p+10)!=54: return None
    w,h,planes,bits,compression,raw=struct.unpack_from("<iiHHII",d,p+18)
    if w<=0 or h==0 or planes!=1 or bits!=24 or compression!=0: return None
    pixels=((w*3+3)//4)*4*abs(h)
    if size!=54+pixels or raw not in (0,pixels): return None
    return size

def jpeg_trailer_size(d,start,end):
    """Recognize ordinary JPEG or the observed Samsung SEF directory."""
    if end-start<4 or d[start:start+3]!=b"\xff\xd8\xff": return None
    if d[end-2:end]==b"\xff\xd9": return 0
    if d[end-4:end]!=b"SEFT":
        # Observed camera debug trailer: ordered tags after JPEG EOI.
        marker=d.rfind(b"\xff\xd9aecDebug",start,end)
        if marker<0: return motion_photo_size(d,start,end)
        trailer=d[marker+2:end]
        if not 1024<=len(trailer)<=262144: return None
        pos=8
        for tag in (b"atmDebug",b"afDebug",b"awbDebug"):
            pos=trailer.find(tag,pos)
            if pos<0: return None
            pos+=len(tag)
        return len(trailer)
    length=u32(d,end-8)
    directory=end-8-length
    if length<12 or directory<start+4 or d[directory:directory+4]!=b"SEFH": return None
    count=u32(d,directory+8)
    if not count or length!=12+12*count: return None
    spans=[]
    for i in range(count):
        entry=directory+12+12*i
        distance,size=struct.unpack_from("<II",d,entry+4)
        p=directory-distance
        if size<8 or p<start+4 or p+size>directory: return None
        name_size=u32(d,p+4)
        if not name_size or name_size>size-8: return None
        if d[p:p+4]!=d[entry:entry+4]: return None
        spans.append((p,p+size))
    spans.sort()
    if spans[-1][1]!=directory or any(a[1]!=z[0] for a,z in zip(spans,spans[1:])): return None
    first=spans[0][0]
    return end-first if d[first-2:first]==b"\xff\xd9" else None

def variable(d,p,limit):
    if p<0 or p+77>limit: return None
    options,kind=struct.unpack_from("<II",d,p+36)
    if kind==12:
        end=p+895
        if end>limit or d[p+57:p+69]!=b"\x0bSOCKEL V1.0": return None
        return dict(offset=p,kind=kind,options=options,name="SOCKEL V1.0",end=end,
                    dimensions=struct.unpack_from("<3H",d,end-6))
    if kind not in (1,2,4,13,14): return None
    n=u32(d,p+69)
    if not n or n%5: return None
    q=p+77+n
    if q+832>limit: return None
    if kind==2:
        length=d[q]
        name=d[q+1:q+1+length]
        if options in (0x0000040f,0x0040040f,0x0050040f) and name.lower().endswith(b".orn") and not any(c<32 for c in name):
            ends=[e for e in (q+832,q+847) if e<=limit and tail_value(d,e) is not None]
            if len(ends)!=1: return None
            end=ends[0]
            return dict(offset=p,kind=kind,options=options,name="ORN",source_path=name.decode("latin-1"),
                        contours=n//5,end=end,embedded=True,tail_double=tail_value(d,end))
        if d[q+804:q+812]!=b"\xff"*4+b"\x78\x00\x00\x00": return None
        if not ((options in (0x0040042e,0x0000042f,0x0040042f) and name==b"MITTELPUNKT" and n==10)
                or (options in (0x0000040d,0x0040040d) and re.fullmatch(rb" ?[0-9]+/KASTEN [0-9]+(?:\.[0-9]+)?",name) and tail_value(d,q+832) is not None)):
            return None
        return dict(offset=p,kind=kind,options=options,name=name.decode("ascii"),
                    contours=n//5,end=q+832,embedded=True)
    if kind==1 and options in (0x0000040f,0x0040040f):
        length=d[q]
        source=d[q+1:q+1+length]
        end=q+(847 if options==0x0000040f else 832)
        if source.lower().endswith(b".stn") and not any(c<32 for c in source) and tail_value(d,end) is not None and end<=limit:
            return dict(offset=p,kind=kind,options=options,name="STN",source_path=source.decode("latin-1"),
                        contours=n//5,end=end,embedded=True,tail_double=tail_value(d,end))
    if kind in (1,4):
        name="IMAGESTN" if kind==1 else "IMAGEBMP"
        marker=b"\x08"+name.encode("ascii")
        if not d.startswith(marker,q): return None
        if d[q+544:q+548]==b"\x03BMP":
            image=q+800
            size=legacy_bmp_size(d,image,limit)
            if size is not None:
                end=image+size+544
                if end<=limit and tail_value(d,end) is not None:
                    return dict(offset=p,kind=kind,options=options,name=name,contours=n//5,
                                end=end,image_format="BMP",declared_image_format="BMP",
                                image_size=size,image_offset=image,jpeg_trailer_size=0,
                                jpeg_trailer_type=None)
        size=u32(d,q+800)
        ext=d[q+804:q+809].upper()
        if size and ext in (b"\x04.JPG",b"\x04.BMP"):
            image=q+1060
            tail=image+size
            end=tail+544
            if end>limit: return None
            if d[end-28:end-20]!=b"\xff"*4+b"\x78\x00\x00\x00": return None
            declared=ext[2:].decode("ascii")
            trailer=jpeg_trailer_size(d,image,tail)
            if trailer is not None:
                actual="JPG"
            elif size>=54 and d[image:image+2]==b"BM" and u32(d,image+2)==size:
                actual="BMP"
            else: return None
            return dict(offset=p,kind=kind,options=options,name=name,contours=n//5,
                        end=end,image_format=actual,declared_image_format=declared,
                        image_size=size,image_offset=image,jpeg_trailer_size=trailer or 0,
                        jpeg_trailer_type=("SEF" if d[tail-4:tail]==b"SEFT" else "MP4" if d[tail-trailer+4:tail-trailer+8]==b"ftyp" else "DEBUG") if trailer else None)
        end=q+1088
        if end>limit or not d.startswith(marker,q): return None
        if tail_value(d,end) is None: return None
        length=d[q+288]
        path=d[q+289:q+289+length].decode("latin-1")
        if not path.lower().endswith((".bmp",".jpg")) or any(ord(c)<32 for c in path): return None
        return dict(offset=p,kind=kind,options=options,name=name,
                    bitmap_path=path,contours=n//5,end=end,tail_double=tail_value(d,end))
    name=b"\x04TEXT" if kind==13 else b"\x03DIM"
    if not d.startswith(name,q): return None
    if d[q+804:q+812]!=b"\xff"*4+b"\x78\x00\x00\x00": return None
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

def incomplete_image(d):
    # Narrow recognition of observed EOF fragments, not complete objects.
    if not d.startswith(MAGIC): return None
    found=[]
    for m in re.finditer(rb"\x08IMAGESTN",d):
        q=m.start()
        p=q-102
        if p<1: continue
        options,kind=struct.unpack_from("<II",d,p+36)
        if kind!=1 or u32(d,p+69)!=25: continue
        shape=(len(d)-p,options,d[p-1])
        if shape not in ((646,0x00420409,1),(902,0x00000409,2)): continue
        path=d[q+289:q+545].split(b"\x00",1)[0]
        if not path.lower().endswith(b".jpg") or any(c<32 for c in path): continue
        if any(d[-64:]): continue
        found.append(dict(offset=p,remaining=len(d)-p,stored_count=d[p-1]))
    return found[0] if len(found)==1 else None

def paired_offsets(objects):
    groups={}
    for o in objects:
        if o["kind"] in (13,14) and o["identifier"]:
            groups.setdefault(o["identifier"],[]).append(o)
    paired=set()
    for group in groups.values():
        if len(group)==2 and {o["kind"] for o in group}=={13,14}:
            paired.update(o["offset"] for o in group)
        elif len(group)>2 and len(group)%2==0:
            pairs=list(zip(group[::2],group[1::2]))
            if all(a["kind"]==13 and z["kind"]==14 and a["end"]==z["offset"] for a,z in pairs):
                paired.update(o["offset"] for o in group)
    return paired

def mixed(d):
    end=object_boundary(d)
    if end is None: return ("incomplete_imagestn" if incomplete_image(d) else "no_text_groups"),[]
    candidates={}
    for m in re.finditer(rb"[\x01\x02\x04\x0c\x0d\x0e]\x00\x00\x00",d[:end]):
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
    if tail_value(d,end) is not None:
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
    reasons,kinds,matches,texts,variants=Counter(),Counter(),Counter(),Counter(),Counter()
    for f in files:
        try:
            d=f.read_bytes()
            if not d.startswith(MAGIC): continue
            totals["modern"]+=1
            reason,objects=mixed(d)
            reasons[reason]+=1
            paired=paired_offsets(objects)
            for o in objects:
                kinds[o["kind"]]+=1
                if "name" in o:
                    variants["embedded_contour" if o.get("embedded") and o["name"]!="MITTELPUNKT" else o["name"]]+=1
                if "image_format" in o:
                    variants[o["name"]+"_"+o["image_format"]]+=1
                    if o.get("jpeg_trailer_size"):
                        variants["JPEG_"+o["jpeg_trailer_type"]]+=1
                    if o["image_format"]!=o.get("declared_image_format",o["image_format"]):
                        variants["image_format_mismatch"]+=1
                if o["kind"]==13:
                    ident=o["identifier"]
                    texts["paired" if o["offset"] in paired else "standalone" if not ident else "unresolved_link"]+=1
                if "path" in o:
                    exact=paths.get(key(o["path"]),[])
                    fallback=names.get(PureWindowsPath(o["path"]).name.casefold(),[])
                    matches["relative_unique" if len(exact)==1 else "relative_ambiguous" if exact else "basename_unique" if len(fallback)==1 else "basename_ambiguous" if fallback else "missing"]+=1
        except (OSError,ValueError,struct.error):
            totals["errors"]+=1
    report=dict(totals,reasons=dict(reasons),types=dict(kinds),text_objects=dict(texts),resource_matches=dict(matches),variants=dict(variants))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report)
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
