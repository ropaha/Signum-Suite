from unittest.mock import patch

from research.tb2_format.legacy.counter import counter_lines
from tb2.jpeg_fast import jpeg_ranges
from tb2.resource_validation import ResourceIndex, resource_references, font_references
from tb2.analyzer import analyze


def sample():
    raw = b"ORN\\ROSE.ORN"
    field = bytes([len(raw)]) + raw
    jpeg = b"\xff\xd8\xff\xe0" + (len(field) + 2).to_bytes(2, "big") + field + b"\xff\xd9"
    return jpeg + b"\x00" + field


def test_reused_ranges_preserve_results():
    for data in (b"", sample(), b"no jpeg"):
        spans = jpeg_ranges(data)
        index = ResourceIndex(None)
        expected = (counter_lines(data, "fast"), resource_references(data),
                    font_references(data), index.check(data, fallback=True))
        with patch("tb2.jpeg_fast.jpeg_ranges", side_effect=AssertionError("duplicate scan")):
            actual = (counter_lines(data, "fast", spans=spans),
                      resource_references(data, spans=spans),
                      font_references(data, spans=spans),
                      index.check(data, fallback=True, spans=spans))
        assertect.call_count == 1


def test_full_mode_does_not_detect_ranges():
    with patch("tb2.jpeg_fast.jpeg_ranges", side_effect=AssertionError("unexpected scan")):
        assert counter_lines(b"", "full") == counter_lines(b"", "full", spans=[])
