"""Historical counter comparison."""
def counter_lines(data, mode, *, spans=None):
    """Legacy comparison only; production uses structural_counter_lines."""
    from research.tb2_format.legacy.muster import extract_counter_lines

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


