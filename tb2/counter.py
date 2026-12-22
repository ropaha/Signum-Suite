"""GUI-independent Signum character counting core."""

SPACE_CODE = 0xFA


def count_glyphs(glyphs):
    """Count glyphs excluding Signum spaces."""
    return sum(c != SPACE_CODE for c in glyphs)


def add_font_count(counts, font, glyphs):
    """Accumulate one line, retaining zero-count font entries."""
    counts[font.upper()] += count_glyphs(glyphs)


def count_characters(lines):
    """Count all non-space glyphs across extracted lines."""
    return sum(count_glyphs(glyphs) for _, glyphs in lines)

def document_counter_lines(doc):
    """Countable original codes, retaining lines even if all glyphs are missing."""
    from tb2.document_model import ParseStatus, GlyphState

    if doc.status != ParseStatus.COMPLETE:
        return []
    lines = []
    for line in doc.lines:
        if not line.glyphs:
            continue
        codes = bytes(g.code for g in line.glyphs if g.state != GlyphState.MISSING)
        if doc.format_id == "FA408904":
            codes = codes.replace(b" ", b"\xfa")
        lines.append((line.font, codes))
    return lines


def structural_counter_lines(data, *, font_index=None):
    """Return nonempty structural lines and diagnostics; never count partial data."""
    from tb2.document_parser import parse_document
    from tb2.document_model import ParseStatus
    from tb2.glyph_validation import assess_document

    doc, diagnostics, _ = assess_document(parse_document(data), font_index)
    warnings = [f"{d.code}: {d.message}" if d.message else d.code for d in diagnostics]
    if doc.status != ParseStatus.COMPLETE:
        return [], [doc.status.value, *warnings]
    return document_counter_lines(doc), warnings
