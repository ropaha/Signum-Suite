"""V68: format detection and dispatch, independent of production code."""
from typing import Callable, Mapping
from .document_model import Document, Diagnostic, ParseStatus

Parser = Callable[[bytes], Document]

FORMATS = {
    bytes.fromhex("048940fa"): "FA408904",
    **{bytes.fromhex(v): name for v, name in (
        ("5003cdab", "ABCD0350"), ("0005cdab", "ABCD0500"),
        ("2507cdab", "ABCD0725"), ("2008cdab", "ABCD0820"),
        ("3008cdab", "ABCD0830"), ("5008cdab", "ABCD0850"),
        ("5108cdab", "ABCD0851"), ("5308cdab", "ABCD0853"),
        ("5408cdab", "ABCD0854"), ("1411cdab", "ABCD1114"),
    )},
}


def detect_format(data: bytes) -> str | None:
    return FORMATS.get(data[:4])


def parse_document(data: bytes, *, readers: Mapping[str, Parser] | None = None) -> Document:
    """Dispatch to an explicitly registered reader; never silently fall back."""
    if len(data) < 4:
        return Document("UNKNOWN", ParseStatus.INCOMPLETE,
                        diagnostics=(Diagnostic("short_header", "Missing format signature", 0),))
    format_id = detect_format(data)
    if format_id is None:
        return Document("UNKNOWN", ParseStatus.UNSUPPORTED,
                        diagnostics=(Diagnostic("unknown_format", data[:4].hex(), 0),))
    if readers is None:
        from .reader_1114 import read_1114
        from .reader_0854 import read_085x
        from .reader_fa408904 import read_fa408904
        readers = {"ABCD1114": read_1114, "FA408904": read_fa408904, **{
            fmt: read_085x for fmt in ("ABCD0350", "ABCD0500", "ABCD0725", "ABCD0820", "ABCD0830", "ABCD0850", "ABCD0851", "ABCD0853", "ABCD0854")
        }}
    reader = readers.get(format_id)
    if reader is None:
        return Document(format_id, ParseStatus.UNSUPPORTED,
                        diagnostics=(Diagnostic("reader_not_implemented", format_id, 0),))
    result = reader(data)
    if result.format_id != format_id:
        raise ValueError("reader returned a different format")
    return result
