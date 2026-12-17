"""V30: narrow sequential probe for ABCD0854; unknown layouts are reported."""
import re
import struct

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


def object_0830(d, p):
    if p + 339 > len(d):
        return "short_object", p
    options, kind = struct.unpack_from("<II", d, p+36)
    if d[p+102:p+111] in (b"\x08IMAGESTN", b"\x08IMAGEBMP"):
        j = p+1156
        if d[j:j+3] == b"\xff\xd8\xff" or d[j:j+2] == b"BM":
            n = struct.unpack_from("<I", d, p+896)[0]
            end = j+n
            if n < 4 or end > len(d):
                return "image_boundary", p
            if d[j:j+2] == b"BM":
                if n < 14 or struct.unpack_from("<I", d, j+2)[0] != n:
                    return "image_boundary", p
            elif d[end-2:end] != b"\xff\xd9":
                return "image_boundary", p
            return "ok", end
        if p+640 <= len(d) and d[p+630:p+640] == bytes(10) and d[p+640:p+651] != b"\x0a$EMBEDDED$" and d[p+640:p+644] != b"\x03JPG":
            return "ok", p+640
        return "unknown_image", p
    if kind == 13 and options == 0x0d and d[p+57:p+62] == b"\x04TEXT":
        if p+598 > len(d):
            return "short_text_object", p
        return "ok", p+598+d[p+597]
    if kind == 12 and options == 0x0d and (d[p+57:p+69] == b"\x0bSOCKEL V1.0" or (d[:4] in (bytes.fromhex("0005cdab"), bytes.fromhex("5003cdab")) and d[p+57:p+64] == b"\x06SOCKEL")):
        return "ok", p+345
    if kind == 2 and options in (0x42e, 0x42f, 0x142f):
        n = struct.unpack_from("<I", d, p+69)[0]
        return "ok", p+339+3*n
    if kind == 2 and options == 0x40d:
        n = struct.unpack_from("<I", d, p+69)[0]
        return "ok", p+359+n
    if kind in (1, 2, 3) and options in (0x40f, 0x4040f, 0x40e, 0xc0f):
        n = struct.unpack_from("<I", d, p+69)[0]
        if n and n % 5 == 0:
            return "ok", p+374+n
        return "unknown_contour", p
    if kind in (1, 2, 3) and options in (0xf, 0x80f, 0x4080f, 0x4000f, 0x4080e, 0x80e, 0xe, 0x4000e):
        n = d[p+57]
        if n and n <= 255 and b"." in d[p+58:p+58+n]:
            return "ok", p+339
    return "unknown_object", p

def object_0350(d, p):
    if p + 114 > len(d):
        return "short_object", p
    options, kind = struct.unpack_from("<II", d, p+36)
    n = d[p+57]
    if kind == 12 and options in (0x0d, 0x0c) and d[p+58:p+58+n].lower() in (b"sockel", b"sockel v1.0"):
        if p + 120 > len(d):
            return "short_object", p
        return "ok", p+120
    if kind == 13 and options == 0x0d and d[p+57:p+62] == b"\x04TEXT":
        if p + 136 > len(d):
            return "short_text_object", p
        return "ok", p+136+d[p+135]
    if kind == 14 and options == 0x0f and d[p+57:p+61] == b"\x03DIM":
        return "ok", p+149
    if kind == 2 and options in (0x142f, 0x142e):
        count = struct.unpack_from("<I", d, p+69)[0]
        return "ok", p+114+3*count
    if kind == 0 and options == 0x0f and 0 < n <= 56:
        if d[p+58:p+58+n].lower().endswith((b".orn", b".bau")):
            return "ok", p+114
    if ((kind in (1, 2) and options == 0x0d) or
            (kind == 2 and options == 0x8d)) and 0 < n <= 56:
        if d[p+58:p+58+n].lower().endswith({1: b".stn", 2: b".orn"}[kind]):
            return "ok", p+114
    if kind == 2 and options == 0x40d:
        count = struct.unpack_from("<I", d, p+69)[0]
        if count and p+134+count <= len(d):
            return "ok", p+134+count
        return "unknown_object", p
    if kind == 2 and options == 0x80f and n == 0:
        if d[p+58:p+74].lower() == b"\x00rn\\w_opre04.orn":
            return "ok", p+114
    if ((kind in (1, 2) and options in (0x0e, 0x80e)) or
            (kind == 1 and options in (0x4080e, 0x4000e))) and 0 < n <= 56:
        if d[p+58:p+58+n].lower().endswith({1: b".stn", 2: b".orn"}[kind]):
            return "ok", p+114
    if kind in (1, 2, 3) and options in (0x0f, 0x80f, 0x4080f, 0x4000f) and 0 < n <= 56:
        name = d[p+58:p+58+n].lower()
        if name.endswith({1: b".stn", 2: b".orn", 3: b".bau"}[kind]):
            return "ok", p+114
    return "unknown_object", p
