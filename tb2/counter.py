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

def structural_counter_lines(data):
    """Return nonempty structural lines and diagnostics; never count partial data."""
    from tb2.document_parser import parse_document
    from tb2.document_model import ParseStatus

    doc = parse_document(data)
    warnings = [f"{d.code}: {d.message}" for d in doc.diagnostics]
    if doc.status != ParseStatus.COMPLETE:
        return [], [doc.status.value, *warnings]
    lines = []
    for line in doc.lines:
        if not line.glyphs:
            continue
        codes = line.original_codes
        if doc.format_id == "FA408904":
            codes = codes.replace(b" ", b"\xfa")
        lines.append((line.font, codes))
    return lines, warnings


def counter_lines(*args, **kwargs):
    """Temporary compatibility wrapper for research callers."""
    from research.tb2_format.legacy.counter import counter_lines as legacy
    return legacy(*args, **kwargs)
