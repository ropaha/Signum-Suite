"""V71: historical ABCD0854 structural adapter."""
import struct
from document_model import Document, Diagnostic, Glyph, GlyphKind, TextLine, TextGroup, ParseStatus
from profile_0854 import probe


def read_0854(data: bytes) -> Document:
    fmt = "ABCD0854"
    try:
        status, row = probe(data, collect=True)
        if status != "equal_eof":
            return Document(fmt, ParseStatus.INCOMPLETE if status.startswith("short_") else ParseStatus.INVALID,
                            diagnostics=(Diagnostic(status, "Historical structure not fully read", row.get("offset")),))
        lines = []
        diagnostics = []
        for offset, font, spans in row["line_records"]:
            glyphs = []
            for q, size in spans:
                if size != 98:
                    # Variable record character location is not yet verified.
                    return Document(fmt, ParseStatus.UNSUPPORTED,
                                    diagnostics=(Diagnostic("variable_character_unverified",
                                                            "Variable glyph needs character offset validation", q),))
                glyphs.append(Glyph(data[q+57], q, size, GlyphKind.ORDINARY,
                                    options=struct.unpack_from("<I", data, q+36)[0]))
            lines.append(TextLine(font, offset, tuple(glyphs)))
        groups = (TextGroup(None, tuple(lines)),) if lines else ()
        return Document(fmt, ParseStatus.COMPLETE, groups, tuple(diagnostics), text_end=row["offset"])
    except (ValueError, IndexError, struct.error) as exc:
        return Document(fmt, ParseStatus.INVALID, diagnostics=(Diagnostic("malformed_structure", str(exc)),))
