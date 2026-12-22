from research.tb2_format.legacy.jpeg_search import search_data
from research.tb2_format.legacy.search_engine import contains_term
from research.tb2_format.legacy.whole_words import contains_whole_word
from research.tb2_format.legacy.muster import variable_contour_lines


def document():
    data = bytearray(356)
    data[:4] = b"\x53\x08\xcd\xab"
    data[0:4] = b"\x53\x08\xcd\xab"
    start = 10
    data.extend(bytes(start + 355 - len(data)))
    data[start - 1:start + 7] = b"\x07EVA2NEU"
    data[start + 285] = 5
    for char, size in zip(b"Abcde", (5, 15, 25, 10, 20)):
        data.extend(size.to_bytes(4, "little") + bytes(4 + size))
        glyph = bytearray(141)
        glyph[0] = glyph[51] = char
        glyph[1:10] = b"\x80abcde\x81\x00\x00"
        data.extend(glyph)
    return bytes(data)


def test_variable_contour_search():
    data = document()
    assert list(variable_contour_lines(data)) == [b"Abcde"]
    assert contains_term(data, "BCD")
    assert not contains_term(data, "BCD", True)
    assert contains_whole_word(data, "abcde")
    assert not contains_whole_word(data, "bcd")
    assert search_data(data, "abcde", whole_word=True)


def test_variable_contour_after_skipped_region():
    data = document()
    assert search_data(data, "abcde", whole_word=True, spans=[(4, 8)])


def test_wrong_header():
    assert not list(variable_contour_lines(b"xxxx" + document()[4:]))
