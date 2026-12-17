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

def counter_lines(data, mode, *, spans=None):
    """Legacy comparison only; production uses structural_counter_lines."""
    from tb2.muster import extract_counter_lines

    if mode != "fast":
        return extract_counter_lines(data)
    from tb2.jpeg_fast import jpeg_ranges
    if spans is None:
        spans = jpeg_ranges(data)
    if not spans:
        return extract_counter_lines(data)
    lines, warnings = [], []
    previous = 0
    for begin, end in spans + [(len(data), len(data))]:
        if begin > previous:
            part_lines, part_warnings = extract_counter_lines(data[previous:begin], file_header=data[:4])
            lines.extend(part_lines)
            warnings.extend(w for w in part_warnings if not w.startswith("Kein bekanntes Schriftformat gefunden:"))
        previous = max(previous, end)
    if not lines:
        warnings.append("Kein bekanntes Schriftformat gefunden: nicht als 0 Zeichen interpretieren.")
    return lines, warnings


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
