"""V30: narrow sequential probe for ABCD0854; unknown layouts are reported."""
import argparse
import json
import re
import struct
from collections import Counter, defaultdict
from pathlib import Path

MAGIC=bytes.fromhex("5408cdab")
FONT=re.compile(r"[\w ().\\\\-]{1,255}")
TAIL=bytes.fromhex("ffffffff78000000")

def motion_photo(d,j,end):
    # Locate an EOI immediately followed by an ISO BMFF ftyp box.
    for m in re.finditer(rb"\xff\xd9.{4}ftyp",d[j:end],re.DOTALL):
        p=j+m.start()+2
        seen=set()
        while p+8<=end:
            size,kind=struct.unpack_from(">I4s",d,p)
            header=8
            if size==1:
                if p+16>end:
                    break
                size=struct.unpack_from(">Q",d,p+8)[0]
                header=16
            if kind not in (b"ftyp",b"moov",b"free",b"mdat",b"skip",b"wide") or size<header or p+size>end:
                break
            seen.add(kind)
            p+=size
        if p==end and {b"ftyp",b"moov",b"mdat"}<=seen:
            return True
    return False

def real48(raw):
    exponent=raw[0]
    if not exponent:
        return 0.0
    mantissa=int.from_bytes(raw[1:],"little")
    return (-1 if mantissa>>39 else 1)*(1+(mantissa&((1<<39)-1))/2**39)*2.0**(exponent-129)

def glyph_geometry(d,q):
    # These are numeric fields, not magic signatures. Keep a broad
    # provisional magnitude guard to flag likely record misalignment.
    return all(1e-8<=abs(real48(d[q+k:q+k+6]))<=1e8 for k in (58,64))

def probe(d, object_delta=None, tail=None, object_reader=None, header_size=545, glyph_size=98, glyph_total_offset=None, line_size=287, collect=False):
    if tail is None:
        tail = TAIL[:4] if d[:4] == bytes.fromhex('5008cdab') else TAIL
    tail_delta = len(tail) - len(TAIL)
    if object_delta is None:
        object_delta = -6 if d[:4] in (bytes.fromhex('5108cdab'), bytes.fromhex('5008cdab')) else 0
    if len(d)<header_size:
        return "short_header",{}
    lines,objects=d[header_size-2:header_size]
    p=header_size
    row=dict(lines=lines,objects=objects,parsed_objects=0,parsed_lines=0,glyphs=0,variable_glyphs=0)
    if collect:
        row["line_records"] = []
    def stop(status):
        row.update(offset=p,next_bytes=d[p:p+24].hex(),remaining=len(d)-p)
        return status,row
    for _ in range(objects):
        if object_reader is not None:
            status, end = object_reader(d, p)
            if status != 'ok':
                return stop(status)
            if not p < end <= len(d):
                return stop('invalid_object_end')
            p = end
            row['parsed_objects'] += 1
            continue
        if p+613+object_delta+tail_delta>len(d):
            return stop("short_object")
        kind=struct.unpack_from("<I",d,p+40)[0]
        if d[p:p+5]==b"\x04SYS1":
            n=d[p+259]
            end=p+908+n
            if not n or end>len(d) or not d[p+260:p+260+n].isdigit() or d[end-43:end-35]!=TAIL:
                return stop("unknown_sys1")
        elif d[p+102:p+111] in (b"\x08IMAGESTN", b"\x08IMAGEBMP"):
            if p+914+object_delta+tail_delta<=len(d) and d[p+902+object_delta:p+906+object_delta]==b"\x00"*4 and d[p+906+object_delta:p+914+object_delta+tail_delta]==tail:
                p+=914+object_delta+tail_delta
                row["parsed_objects"]+=1
                continue
            j=p+1162+object_delta
            if j+14>len(d) or (d[j:j+3]!=b"\xff\xd8\xff" and d[j:j+2]!=b"BM"):
                return stop("unknown_image")
            size=struct.unpack_from("<I",d,j-260)[0]
            end=j+size+268+tail_delta
            if size<4 or end>len(d) or d[end-len(tail):end]!=tail:
                return stop("image_boundary")
            if d[j:j+2]==b"BM":
                if size<14 or struct.unpack_from("<I",d,j+2)[0]!=size:
                    return stop("image_boundary")
            elif d[j+size-2:j+size]!=b"\xff\xd9" and not motion_photo(d,j,j+size):
                return stop("image_boundary")
        else:
            options=struct.unpack_from("<I",d,p+36)[0]
            n=struct.unpack_from("<I",d,p+69)[0]
            end=p+613+object_delta+tail_delta
            if d[end-len(tail):end]!=tail:
                if kind in (1,2,3) and options in (0x40f,0x4040f,0x40e,0xc0f):
                    end=p+648+n+object_delta+tail_delta
                elif kind==2 and options==0x40d:
                    end=p+633+n+object_delta+tail_delta
                elif kind==2 and options in (0x42e,0x42f,0x142f):
                    end=p+613+3*n+object_delta+tail_delta
            if end>len(d) or d[end-len(tail):end]!=tail:
                return stop("unknown_object")
            # Historical SOCKEL: six dimension bytes follow the ordinary tail.
            if kind==12 and options==0x0d and d[p+57:p+69]==b"\x0bSOCKEL V1.0":
                if end+6>len(d):
                    return stop("short_sockel")
                end+=6
        p=end
        row["parsed_objects"]+=1
    row["text_start"]=p
    for _ in range(lines):
        if p+line_size>len(d):
            return stop("short_line")
        n=d[p]
        count=d[p+line_size-1]
        if not n or not FONT.fullmatch(d[p+1:p+1+n].decode("latin-1")) or d[p+line_size-2]!=1:
            return stop("unknown_line")
        end=p+line_size
        spans = [] if collect else None
        for _ in range(count):
            q=end
            if q+glyph_size>len(d):
                return stop("short_glyphs")
            if glyph_size == 98 and d[q+36:q+38] in (b"\x0f\x04", b"\x0d\x04"):
                nbytes=struct.unpack_from("<I",d,q+69)[0]
                size=149+nbytes
                if not nbytes or nbytes%5 or q+size>len(d):
                    row.update(glyph_offset=q,contour_bytes=nbytes)
                    return stop("invalid_variable_glyph")
                row["variable_glyphs"]+=1
            elif glyph_geometry(d,q):
                size=glyph_size
            else:
                row.update(glyph_offset=q,glyph_marker=d[q+58],glyph_signature=d[q+64:q+67].hex(),font=d[p+1:p+1+n].decode("latin-1"))
                return stop("unknown_glyph")
            if collect:
                spans.append((q, size))
            end=q+size
        if collect:
            row["line_records"].append((p, d[p+1:p+1+n].decode("latin-1"), spans))
        row["parsed_lines"]+=1
        row["glyphs"]+=count
        p=end
    if glyph_total_offset is not None:
        row["expected_glyphs"] = struct.unpack_from("<H", d, glyph_total_offset)[0]
        if row["glyphs"] != row["expected_glyphs"]:
            row["glyph_count_warning"] = "glyph_count_mismatch"
            row["glyph_count_delta"] = row["glyphs"] - row["expected_glyphs"]
    return stop("equal_eof" if p==len(d) else "trailing_data")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths",nargs="+",type=Path)
    ap.add_argument("--output",required=True,type=Path)
    ap.add_argument("--include-paths",action="store_true")
    args=ap.parse_args()
    files=sorted({f for p in args.paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file() and f.suffix.lower() in (".tb2",".tbl")})
    totals=Counter(files=len(files),matched=0,errors=0)
    outcomes=Counter()
    samples=defaultdict(list)
    for f in files:
        try:
            with f.open("rb") as stream:
                if stream.read(4)!=MAGIC:
                    continue
                d=MAGIC+stream.read()
            totals["matched"]+=1
            status,row=probe(d)
            outcomes[status]+=1
            if len(samples[status])<10:
                if args.include_paths:
                    row["file"]=str(f)
                samples[status].append(row)
        except (OSError,ValueError,struct.error) as exc:
            totals["errors"]+=1
            if len(samples["error"])<10:
                samples["error"].append(dict(error=str(exc)))
    report=dict(version="V30",format="ABCD0854",totals=dict(totals),outcomes=dict(outcomes),samples=dict(samples))
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["totals"],report["outcomes"])
    return int(bool(totals["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
