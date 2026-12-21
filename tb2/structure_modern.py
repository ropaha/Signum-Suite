"""Sequential ABCD1114 reader helpers, extracted from the validated research implementation."""
import math
import re
import struct
from pathlib import PureWindowsPath

MAGIC = bytes.fromhex("1411cdab")
SIZE = 889
IDENTITY = (1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
FONT_NAME = re.compile(r"[A-Za-z0-9À-ÖØ-öø-ÿ_ .()#&+'-]+(?:[\\/][A-Za-z0-9À-ÖØ-öø-ÿ_ .()#&+'-]+)*")

def real48(raw):
    if len(raw) != 6:
        raise ValueError("Real48 requires six bytes")
    if not raw[0]:
        return 0.0
    mantissa = int.from_bytes(raw[1:], "little")
    return (-1 if mantissa >> 39 else 1) * (1 + (mantissa & ((1 << 39)-1)) / 2**39) * 2.0**(raw[0]-129)


def plausible_geometry(line):
    return all(0.001 <= abs(g[k]) <= 100 for g in line['glyphs']
               for k in ('scale_x', 'scale_y'))


def walk(data, start, count):
    glyphs = []
    for _ in range(count):
        if start < 0 or start+70 > len(data):
            return []
        matrix = [real48(data[start+i:start+i+6]) for i in range(0,36,6)]
        options = struct.unpack_from("<I",data,start+36)[0]
        plus_y = struct.unpack_from("<i",data,start+43)[0]
        record = start+57
        edited = options & 0xffff == 0x040f
        balken = options == 0x0440040D
        p = record
        if edited or balken:
            if p+20 > len(data):
                return []
            plus_y, digi_width, digi_height, size = struct.unpack_from("<4I",data,p)
            if not size or size%5 or p+(60 if balken else 20)+size+13 > len(data):
                return []
            p += (60 if balken else 20)+size
        if p+13 > len(data) or data[p]<32:
            return []
        glyph = dict(start=start, offset=p, record_offset=record,
                     code=data[p], edited=edited, balken=balken, matrix=matrix,
                     goptions=options, plus_y=plus_y,
                     scale_x=real48(data[p+1:p+7]), scale_y=real48(data[p+7:p+13]))
        if p+35 <= len(data):
            glyph.update(vx=struct.unpack_from("<i",data,p+13)[0],
                         vy=struct.unpack_from("<i",data,p+17)[0],
                         width=struct.unpack_from("<i",data,p+31)[0])
        if edited or balken:
            glyph.update(digi_width=digi_width,digi_height=digi_height,points=size//5)
        glyphs.append(glyph)
        start = p+49+(175 if balken else (31 if edited else 0))
    return glyphs


def read_line(data, start):
    if start < 0 or start+287 > len(data):
        return None
    n=data[start]
    font=data[start+1:start+1+n].decode("latin-1")
    count=data[start+286]
    if not n or not count or data[start+285]!=1 or not FONT_NAME.fullmatch(font):
        return None
    gap,height,length,width=struct.unpack_from("<h3H",data,start+256)
    if not height or not width:
        return None
    glyphs=walk(data,start+287,count)
    if not glyphs:
        return None
    line=dict(offset=start+1,font=font,count=count,glyphs=glyphs,
              gap=gap,height=height,length=length,width_percent=width,
              spacing_percent=data[start+264],flags=data[start+265],
              vy=struct.unpack_from("<i",data,start+281)[0])
    if not plausible_geometry(line):
        return None
    last=glyphs[-1]
    end=last["offset"]+49+(175 if last.get("balken") else 31*last["edited"])
    if end>len(data):
        return None
    return line,end


def read_group(data,start):
    if start<0 or start+129>len(data):
        return None
    matrix=struct.unpack_from("<16d",data,start)
    count=data[start+128]
    if not count or not all(math.isfinite(x) for x in matrix):
        return None
    # Observed homogeneous affine matrix; provisional acceptance rule.
    if any(abs(matrix[i])>1e-8 for i in (3,7,11)) or abs(matrix[15]-1)>1e-8:
        return None
    lines=[]
    pos=start+129
    for _ in range(count):
        result=read_line(data,pos)
        if result is None:
            return None
        line,pos=result
        lines.append(line)
    return dict(start=start,end=pos,matrix=matrix,count=count,lines=lines)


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


def motion_photo_size(d,start,end):
    # Require explicit XMP metadata, a JPEG EOI at the declared video boundary,
    # and a complete sequence of bounded ISO BMFF top-level boxes.
    head=d[start:min(end,start+262144)]
    if not re.search(rb'GCamera:MotionPhoto="1"',head): return None
    # Split once at closing tags: unmatched opening tags cannot trigger
    # repeated scans of the remaining XMP header.
    sizes=[]
    for segment in head.split(b'</rdf:li>')[:-1]:
        opening=re.search(rb'<rdf:li\b',segment)
        if opening is None: continue
        if segment.find(b'>',opening.end())<0: continue
        item=segment[opening.start():]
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


def read_header(data):
    if not data.startswith(MAGIC):
        raise ValueError("Unsupported version")
    pos=4
    strings=[]
    for _ in range(2):
        if pos+4>len(data):
            raise ValueError("Truncated string length")
        n=struct.unpack_from("<I",data,pos)[0]
        pos+=4
        if not 0<n<=4096 or pos+n>len(data):
            raise ValueError("Invalid string length")
        strings.append(data[pos:pos+n].decode("latin-1"))
        pos+=n
    if pos+20>len(data):
        raise ValueError("Truncated dimensions")
    values=[real48(data[pos+i:pos+i+6]) for i in (2,8,14)]
    return dict(version=strings[0],exe=strings[1],unknown=data[pos:pos+2].hex(),
                width=values[0],height=values[1],factor=values[2],end=pos+20)


def sequential_header(d):
    h=read_header(d)
    p=h["end"]+334
    paths=[]
    for _ in range(3):
        if p+4>len(d): raise ValueError("truncated path length")
        n=struct.unpack_from("<I",d,p)[0]
        p+=4
        if n>4096 or p+n>len(d): raise ValueError("invalid path length")
        raw=d[p:p+n]
        if any(c<32 for c in raw): raise ValueError("invalid path bytes")
        paths.append(raw.decode("latin-1"))
        p+=n
    p+=185
    if p>=len(d): raise ValueError("missing object counter")
    return dict(start=p+1,count=d[p],paths=paths)


def counted_objects(d):
    h=sequential_header(d)
    p=h["start"]
    objects=[]
    for i in range(h["count"]):
        choices=[]
        fixed=read_object(d,p)
        if fixed:
            choices.append(dict(fixed,end=p+SIZE))
        obj=variable(d,p,len(d))
        if obj:
            choices.append(obj)
        if len(choices)!=1:
            return h,objects,p,"ambiguous" if choices else "unreadable"
        obj=choices[0]
        if not p<obj["end"]<=len(d):
            return h,objects,p,"invalid_end"
        objects.append(obj)
        p=obj["end"]
    return h,objects,p,"complete"


def counted_groups(d,p):
    if p+4>len(d):
        return None,[],p,"missing_count"
    count=struct.unpack_from("<I",d,p)[0]
    p+=4
    groups=[]
    if count>10000 or count>(len(d)-p)//129:
        return count,groups,p,"invalid_count"
    for _ in range(count):
        group=read_group(d,p)
        if group is None and p+129<=len(d):
            matrix=struct.unpack_from("<16d",d,p)
            if matrix==IDENTITY and d[p+128]==0:
                group=dict(start=p,end=p+129,matrix=matrix,count=0,lines=[])
        if group is None:
            return count,groups,p,"unreadable_group"
        groups.append(group)
        p=group["end"]
    return count,groups,p,"complete"


