"""V50: narrow structural probe for the observed FA408904 layout."""
import re

MAGIC = bytes.fromhex("048940fa")

def probe(d, collect=False):
    row = dict(lines=0, glyphs=0, text_start=77, texts=[])
    if collect:
        row['line_records'] = []
    p = 77
    def stop(status):
        row.update(offset=p, remaining=len(d)-p)
        return status, row
    if len(d) < 77 or d[:4] != MAGIC:
        return stop("short_or_invalid_header")
    # Only the observed one-resource layout is supported.
    if d[28:30] != b"\x01\x0a" or not d[30:40].lower().endswith(b".stn"):
        return stop("unknown_header")
    while p < len(d):
        if p+97 > len(d):
            return stop("short_line")
        h = d[p:p+97]
        n = h[13]
        if (h[0] != 7 or not re.fullmatch(rb"[A-Za-z0-9_ ]{7}", h[1:8])
                or not 0 < n <= 59 or h[73] != n
                or h[74:79] != b"\x00\x00\x00\x00\x01"):
            return stop("unknown_line")
        end = p+97+24*n
        if end > len(d):
            return stop("short_glyphs")
        chars = bytearray()
        for q in range(p+97, end, 24):
            if d[q+5] != 1 or d[q+10] != 0x81 or d[q+16] != 0x81:
                return stop("unknown_glyph")
            chars.append(d[q])
        if chars != h[14:14+n]:
            return stop("text_mismatch")
        row["texts"].append(dict(font=h[1:8].decode("ascii"),
                                 text=chars.decode("latin-1"), count=n))
        if collect:
            row["line_records"].append((p, h[1:8].decode("ascii"),
                                        [(q, 24) for q in range(p+97, end, 24)]))
        row["lines"] += 1
        row["glyphs"] += n
        p = end
    return stop("equal_eof" if row["lines"] else "no_lines")

