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
    return search_bytes_with_document(data, regex)[0]


def search_bytes_with_document(data, regex):
    """Return the search result and parsed document without parsing twice."""
    doc = parse_document(data)
    return search_document(doc, regex), doc


def format_search_issue(path, doc):
    codes = ", ".join(dict.fromkeys(d.code for d in doc.diagnostics))
    return f"{path}: {doc.status.value}" + (f": {codes}" if codes else "")
