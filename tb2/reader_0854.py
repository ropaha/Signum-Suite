"""V76: historical ABCD structural adapter."""
import struct
from .document_model import Document, Diagnostic, Glyph, GlyphKind, TextLine, TextGroup, ParseStatus
from .structure_historical import probe
from .structure_historical import object_0830
from .structure_historical import object_0350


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
        ("5003cdab", "0350"), ("0005cdab", "0500"), ("2507cdab", "0725"),
        ("2008cdab", "0820"), ("3008cdab", "0830"),
        ("5008cdab", "0850"), ("5108cdab", "0851"),
        ("5308cdab", "0853"), ("5408cdab", "0854"),
    )}.get(data[:4])
    if fmt is None:
        raise ValueError("Not a supported historical ABCD signature")
    try:
        object_reader = object_0830 if fmt in ("ABCD0820", "ABCD0830") else None
        layouts = {
            "ABCD0350": dict(object_reader=object_0350, header_size=36, glyph_size=80, glyph_total_offset=32, line_size=49),
            "ABCD0500": dict(object_reader=object_0830, header_size=36, glyph_size=80, glyph_total_offset=32),
            "ABCD0725": dict(object_reader=object_0830, header_size=36, glyph_size=587, glyph_total_offset=32),
        }
        layout = layouts.get(fmt, dict(object_reader=object_reader))
        status, row = probe(data, collect=True, **layout)
        if status != "equal_eof":
            return Document(fmt, ParseStatus.INCOMPLETE if status.startswith("short_") else ParseStatus.INVALID,
                            diagnostics=(Diagnostic(status, "Historical structure not fully read", row.get("offset")),))
        lines = []
        diagnostics = []
        if row.get("glyph_count_warning"):
            diagnostics.append(Diagnostic("glyph_count_mismatch",
                f"Header: {row['expected_glyphs']}; stored: {row['glyphs']}", 32))
        for offset, font, spans in row["line_records"]:
            glyphs = []
            for q, size in spans:
                glyph = (Glyph(data[q+57], q, size, options=struct.unpack_from("<I", data, q+36)[0])
                         if fmt in layouts else read_glyph(data, q, size))
                if glyph is None:
                    return Document(fmt, ParseStatus.UNSUPPORTED,
                                    diagnostics=(Diagnostic("variable_options_unverified",
                                                            "Unverified variable glyph options", q),))
                glyphs.append(glyph)
            lines.append(TextLine(font, offset, tuple(glyphs)))
        groups = (TextGroup(None, tuple(lines)),) if lines else ()
        return Document(fmt, ParseStatus.COMPLETE, groups, tuple(diagnostics), expected_glyphs=row.get("expected_glyphs"), text_end=row["offset"])
    except (ValueError, IndexError, struct.error) as exc:
        return Document(fmt, ParseStatus.INVALID, diagnostics=(Diagnostic("malformed_structure", str(exc)),))


# Preserve the existing reader entry point.
read_0854 = read_085x
