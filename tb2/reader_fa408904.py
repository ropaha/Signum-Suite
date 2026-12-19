"""V77: adapter for the narrowly verified FA408904 layout."""
from .document_model import Document, Diagnostic, Glyph, TextLine, TextGroup, ParseStatus
from .structure_ancient import MAGIC, probe


def read_fa408904(data: bytes) -> Document:
    fmt = "FA408904"
    if data[:4] != MAGIC:
        raise ValueError("Not an FA408904 signature")
    status, row = probe(data, collect=True)
    if status != "equal_eof":
        state = (ParseStatus.INCOMPLETE if status.startswith("short_")
                 else ParseStatus.UNSUPPORTED if status.startswith("unknown_")
                 else ParseStatus.INVALID)
        return Document(fmt, state, diagnostics=(
            Diagnostic(status, "Ancient structure not fully read", min(row["offset"], len(data))),))
    lines = tuple(TextLine(font, offset, tuple(Glyph(data[q], q, size)
                  for q, size in spans)) for offset, font, spans in row["line_records"])
    return Document(fmt, ParseStatus.COMPLETE, (TextGroup(None, lines),),
                    text_end=row["offset"])
