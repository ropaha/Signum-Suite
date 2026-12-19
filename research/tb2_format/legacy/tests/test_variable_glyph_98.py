from research.tb2_format.legacy.muster import extract_counter_lines


def test_variable_grotesk_records():
    data = bytearray(400)
    data[:4] = bytes.fromhex("5408cdab")
    start = 57
    data[start - 1] = 10
    data[start:start + 10] = b"GROTESK5V2"
    data[start + 285] = 5
    signature = bytes.fromhex("8034ade3cd49810000")

    def record(char, size=98):
        glyph = bytearray(size)
        glyph[0] = char
        glyph[1:10] = signature
        if size == 129:
            glyph[51] = char
            glyph[54:70] = bytes.fromhex("00001234") * 4
            glyph[72:75] = b"\x81\x00\x00"
        elif size > 129:
            glyph[78:80] = b"\x04\x00"
            glyph[110:114] = (size - 118).to_bytes(4, "little")
        return glyph

    for char, size in zip(b"ABCDZ", (98, 323, 129, 408, 98)):
        data.extend(record(char, size))
    del data[-57:]
    assert extract_counter_lines(bytes(data)) == ([("GROTESK5V2", b"ABCDZ")], [])
