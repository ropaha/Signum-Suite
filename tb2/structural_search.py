"""Search actual stored Signum text lines, never arbitrary binary bytes."""
import re
from tb2.document_parser import parse_document
from tb2.document_model import ParseStatus
from tb2.word_boundaries import is_word_char


def compile_query(term, case_sensitive=False, whole_word=False):
    if not term:
        raise ValueError("Empty search term")
    left = r"(?<!\w)" if whole_word and is_word_char(term[0]) else ""
    right = r"(?!\w)" if whole_word and is_word_char(term[-1]) else ""
    return re.compile(left + re.escape(term) + right, 0 if case_sensitive else re.IGNORECASE)


def document_texts(doc):
    return [(line.font, line.original_codes.replace(b"\xfa", b" ").decode("cp850"))
            for line in doc.lines if line.glyphs]


def search_document(doc, regex):
    """Return None for unreadable documents, otherwise a Boolean hit."""
    if doc.status != ParseStatus.COMPLETE:
        return None
    return any(regex.search(value) for _, value in document_texts(doc))


def search_bytes(data, regex):
    return search_document(parse_document(data), regex)
