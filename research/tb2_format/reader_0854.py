"""V75: historical ABCD0820/0830 and ABCD085x structural adapter."""
import struct
from document_model import Document, Diagnostic, Glyph, GlyphKind, TextLine, TextGroup, ParseStatus
from profile_0854 import probe
from profile_0830 import object_0830


def read_glyph(data, q, size):
    options = struct.unpack_from("<I", data, q+36)[0]
    if size == 98:
        return Glyph(data[q+57], q, size, GlyphKind.ORDINARY, options=options)
    if options not in (0x040f, 0x040d):
        return None
    n = struct.unpack_from("<I", data, q+69)[0]
    if not n or n % 5 or size != 149+n or q+size > len(data):
        raise ValueError("Invalid variable glyph span")
    kind = GlyphKind.BALKEN if options == 0x040d else GlyphKind.EDITED
    return Glyph(data[q+77+n], q, size, kind, options=options)


def read_085x(data: bytes) -> Document:
    fmt = {bytes.fromhex(m): f"ABCD{v}" for m, v in (
        ("2008cdab", "0820"), ("3008cdab", "0830"),
        ("5008cdab", "0850"), ("5108cdab", "0851"),
        ("5308cdab", "0853"), ("5408cdab", "0854"),
    )}.get(data[:4])
    if fmt is None:
        raise ValueError("Not a supported ABCD08xx signature")
    try:
        object_reader = object_0830 if fmt in ("ABCD0820", "ABCD0830") else None
        status, row = probe(data, object_reader=object_reader, collect=True)
        if status != "equal_eof":
            return Document(fmt, ParseStatus.INCOMPLETE if status.startswith("short_") else ParseStatus.INVALID,
                            diagnostics=(Diagnostic(status, "Historical structure not fully read", row.get("offset")),))
        lines = []
        diagnostics = []
        for offset, font, spans in row["line_records"]:
            glyphs = []
            for q, size in spans:
                glyph = read_glyph(data, q, size)
                if glyph is None:
                    return Document(fmt, ParseStatus.UNSUPPORTED,
                                    diagnostics=(Diagnostic("variable_options_unverified",
                                                            "Unverified variable glyph options", q),))
                glyphs.append(glyph)
            lines.append(TextLine(font, offset, tuple(glyphs)))
        groups = (TextGroup(None, tuple(lines)),) if lines else ()
        return Document(fmt, ParseStatus.COMPLETE, groups, tuple(diagnostics), text_end=row["offset"])
    except (ValueError, IndexError, struct.error) as exc:
        return Document(fmt, ParseStatus.INVALID, diagnostics=(Diagnostic("malformed_structure", str(exc)),))


# Preserve the existing reader entry point.
read_0854 = read_085x
