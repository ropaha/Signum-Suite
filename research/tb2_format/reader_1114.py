"""V69 structural adapter for ABCD1114; glyph validity is not evaluated."""
import struct
from document_model import Document, Diagnostic, Glyph, GlyphKind, TextLine, TextGroup, ParseStatus
from profile_counted_objects import counted_objects
from profile_counted_groups import counted_groups
from parse_mixed_objects import incomplete_image


def read_1114(data: bytes) -> Document:
    fmt = "ABCD1114"
    try:
        h, objects, p, status = counted_objects(data)
        if status != "complete":
            fragment = incomplete_image(data) if status == "unreadable" else None
            known = (fragment is not None and not objects and
                     fragment["offset"] == p == h["start"] and
                     fragment["stored_count"] == h["count"])
            return Document(fmt, ParseStatus.INCOMPLETE if known else ParseStatus.INVALID,
                            diagnostics=(Diagnostic("incomplete_imagestn" if known else
                                                    "object_" + status, status, p),))
        count, groups, end, status = counted_groups(data, p)
        if status != "complete":
            return Document(fmt, ParseStatus.INCOMPLETE if status == "missing_count" else ParseStatus.INVALID,
                            diagnostics=(Diagnostic(status, "Text group parsing failed", end),))
        result = []
        for group in groups:
            lines = []
            for line in group["lines"]:
                glyphs = []
                for g in line["glyphs"]:
                    kind = GlyphKind.BALKEN if g["balken"] else GlyphKind.EDITED if g["edited"] else GlyphKind.ORDINARY
                    stop = g["offset"] + 49 + (175 if g["balken"] else 31 if g["edited"] else 0)
                    glyphs.append(Glyph(g["code"], g["start"], stop - g["start"], kind,
                                        plus_y=g["plus_y"], width=g.get("width"), options=g["goptions"]))
                lines.append(TextLine(line["font"], line["offset"] - 1, tuple(glyphs),
                                      height=line["height"], length=line["length"], gap=line["gap"]))
            result.append(TextGroup(group["start"], tuple(lines), tuple(group["matrix"])))
        return Document(fmt, ParseStatus.COMPLETE, tuple(result), text_end=end)
    except (ValueError, struct.error, IndexError) as exc:
        return Document(fmt, ParseStatus.INVALID,
                        diagnostics=(Diagnostic("malformed_structure", str(exc)),))
