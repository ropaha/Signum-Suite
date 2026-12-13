import os

import pytest
from PIL import Image

from tb2 import file_preview


def test_decode_glyphs():
    assert file_preview.decode_glyphs(b"M\x81ller\xfa\x8e\x99\x9a\xe1") == "Müller ÄÖÜß"


def test_read_preview_preserves_order_and_warnings(tmp_path, monkeypatch):
    path = tmp_path / "example.TB2"
    path.write_bytes(b"example")

    def parse(data, mode):
        assert data == b"example"
        assert mode == "fast"
        return [("GROTESK3", b"Klara\xfaBeispiel"), ("EVA4", b"geb.\xfaMeyer")], ["warning"]

    monkeypatch.setattr(file_preview, "counter_lines", parse)
    assert file_preview.read_preview(path) == (
        [("GROTESK3", "Klara Beispiel"), ("EVA4", "geb. Meyer")], ["warning"]
    )


def test_design_missing(tmp_path):
    source = tmp_path / "example.TB2"
    source.touch()
    assert file_preview.read_design(source) == (None, False)


def test_design_uppercase_and_stale(tmp_path):
    source = tmp_path / "example.TB2"
    source.touch()
    jpg = source.with_suffix(".JPG")
    Image.new("RGB", (160, 90)).save(jpg)
    os.utime(jpg, ns=(1000000000, 1000000000))
    os.utime(source, ns=(2000000000, 2000000000))
    image, stale = file_preview.read_design(source)
    assert image.size == (160, 90)
    assert stale


def test_design_corrupt(tmp_path):
    source = tmp_path / "example.TB2"
    source.touch()
    source.with_suffix(".jpg").write_bytes(b"invalid")
    with pytest.raises(OSError):
        file_preview.read_design(source)


@pytest.mark.parametrize("rows, expected", [
    ([], False),
    ([("EVA4", "ö d")], False),
    ([("EVA4", "a"), ("EVA4", "bc")], False),
    ([("EVA4", "a b c")], True),
])
def test_preview_text_threshold(rows, expected):
    assert file_preview.has_preview_text(rows) is expected


@pytest.mark.parametrize("size, bounds, expected", [
    ((160, 90), (640, 360), (640, 360)),
    ((1600, 900), (640, 360), (640, 360)),
    ((100, 100), (640, 360), (360, 360)),
])
def test_scale_design(size, bounds, expected):
    assert file_preview.scale_design(Image.new("RGB", size), *bounds).size == expected


def test_worker_recovers_from_unexpected_design_error(monkeypatch):
    import queue
    from types import SimpleNamespace

    def fail(path):
        raise MemoryError("design too large")

    monkeypatch.setattr(file_preview, "read_preview", lambda path: ([("EVA4", "Text")], []))
    monkeypatch.setattr(file_preview, "read_design", fail)
    monkeypatch.setattr(file_preview.threading, "Thread",
                        lambda target, daemon: SimpleNamespace(start=target))
    preview = SimpleNamespace(path="example.TB2", running=False, results=queue.Queue(),
                              after=lambda delay, callback: None, _poll=lambda: None)
    file_preview.FilePreview._start(preview)
    assert preview.results.get_nowait() == (
        "example.TB2", [("EVA4", "Text")], [], None, None, False, True)


def test_resize_debounces_and_cancels_pending_render():
    from types import SimpleNamespace

    pending = {}
    rendered = []
    next_id = iter(range(10))

    def after(delay, callback):
        assert delay == 150
        token = next(next_id)
        pending[token] = callback
        return token

    preview = SimpleNamespace(design=object(), resize_timer=None, after=after,
                              after_cancel=lambda token: pending.pop(token, None),
                              _render_design=lambda: rendered.append(True))
    preview._cancel_design_render = lambda: file_preview.FilePreview._cancel_design_render(preview)
    for _ in range(5):
        file_preview.FilePreview._schedule_design_render(preview)
    assert len(pending) == 1
    assert not rendered
    pending.pop(preview.resize_timer)()
    assert rendered == [True]
    file_preview.FilePreview._schedule_design_render(preview)
    preview._cancel_design_render()
    assert not pending
    assert preview.resize_timer is None
    preview.design = None
    file_preview.FilePreview._schedule_design_render(preview)
    assert not pending
