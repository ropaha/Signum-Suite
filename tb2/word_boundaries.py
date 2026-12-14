"""Shared word-boundary predicates for text and Signum glyphs."""


def is_word_char(char: str) -> bool:
    return char.isalnum() or char == "_"


def is_word_byte(value: int) -> bool:
    # Bei OEM- und ANSI-Codepages sind Buchstaben ab 0x80 unterschiedlich
    # belegt. Lieber einen fraglichen Nachbarn als Wortbestandteil behandeln.
    if value in (0x20, 0xfa, 0x2d): return False
    for encoding in ("cp850", "cp437", "cp1252", "latin-1"):
        char = bytes((value,)).decode(encoding, errors="replace")
        if is_word_char(char):
            return True
    return False
