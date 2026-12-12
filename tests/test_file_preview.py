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
