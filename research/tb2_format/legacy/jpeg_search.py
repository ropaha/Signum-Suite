"""Historical JPEG-skipping search comparison."""
from collections.abc import Iterator, Sequence
from tb2 import jpeg_fast


def jpeg_ranges(data):
    return jpeg_fast.jpeg_ranges(data)

def _plain_segments(data: bytes, spans: Sequence[tuple[int, int]]) -> Iterator[bytes]:
    """Yield unchanged regions outside sorted JPEG ranges."""
    if not spans:
        yield data
        return
    previous = 0
    for start, end in spans:
        if start > previous:
            yield data[previous:start]
        previous = max(previous, end)
    if previous < len(data):
        yield data[previous:]


def contains_term_fast(data: bytes, term: str, case_sensitive: bool = False,
                       *, spans: Sequence[tuple[int, int]] | None = None) -> bool:
    from research.tb2_format.legacy.search_engine import contains_term
    from research.tb2_format.legacy.variable_search import matches_variable_contour

    if spans is None:
        spans = jpeg_ranges(data)
    return any(contains_term(part, term, case_sensitive)
               or matches_variable_contour(part, term, case_sensitive, file_header=data[:4])
               for part in _plain_segments(data, spans))


def search_data(data: bytes, term: str, case_sensitive: bool = False,
                whole_word: bool = False,
                *, spans: Sequence[tuple[int, int]] | None = None) -> bool:
    """Search prepared data outside JPEGs; reuse ranges in both stages.

    Callers are responsible for resource-path masking before this search.
    Supplied ranges must correspond to the data and be sorted by offset.
    """
    if spans is None:
        spans = jpeg_ranges(data)
    if not contains_term_fast(data, term, case_sensitive, spans=spans):
        return False
    if not whole_word:
        return True
    from research.tb2_format.legacy.whole_words import contains_whole_word
    from research.tb2_format.legacy.variable_search import matches_variable_contour

    return any(contains_whole_word(part, term, case_sensitive)
               or matches_variable_contour(part, term, case_sensitive, True, file_header=data[:4])
               for part in _plain_segments(data, spans) if part)
