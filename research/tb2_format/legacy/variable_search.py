"""Search validated variable-length glyph lines."""
from tb2.word_boundaries import is_word_byte, is_word_char
from research.tb2_format.legacy.glyphs import glyph_char_codes
from research.tb2_format.legacy.muster import variable_contour_lines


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
                if is_word_char(term[0]) and start and is_word_byte(line[start - 1]):
                    continue
                if is_word_char(term[-1]) and end < len(line) and is_word_byte(line[end]):
                    continue
            return True
    return False
