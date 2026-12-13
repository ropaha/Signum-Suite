"""Search validated variable-length glyph lines."""
from tb2.glyphs import glyph_char_codes
from tb2.muster import variable_contour_lines


def _word(value):
    return value not in (0x20, 0xfa, 0x2d) and any(
        (char := bytes((value,)).decode(encoding, errors="replace")).isalnum() or char == "_"
        for encoding in ("cp850", "cp437", "cp1252", "latin-1")
    )


def matches_variable_contour(data, term, case_sensitive=False, whole_word=False, *, file_header=None):
    if not term or (data[:4] if file_header is None else file_header) != b"\x53\x08\xcd\xab":
        return False
    codes = [glyph_char_codes(char, case_sensitive) for char in term]
    if any(not allowed for allowed in codes):
        return False
    for line in variable_contour_lines(data, file_header):
        for start in range(len(line) - len(codes) + 1):
            end = start + len(codes)
            if not all(value in allowed for value, allowed in zip(line[start:end], codes)):
                continue
            if whole_word:
                if (term[0].isalnum() or term[0] == "_") and start and _word(line[start - 1]):
                    continue
                if (term[-1].isalnum() or term[-1] == "_") and end < len(line) and _word(line[end]):
                    continue
            return True
    return False
