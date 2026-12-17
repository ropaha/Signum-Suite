from tb2 import unsupported_files
from tb2.unsupported_files import format_report, unsupported_file


def test_known_and_short_headers(tmp_path):
    assert unsupported_file(tmp_path / "a.TBL", bytes.fromhex("1411cdab")) is None
    assert unsupported_file(tmp_path / "a.TBL", b"abc") is None


def test_unknown_version_report(tmp_path, monkeypatch):
    monkeypatch.setattr(unsupported_files, "_", lambda text: text)
    path = tmp_path / "Müller.TBL"
    entry = unsupported_file(path, bytes.fromhex("1511cdab"))
    assert entry.signature == "ABCD1115"
    assert entry.known_family
    report = format_report([entry, entry])
    assert str(path) in report
    assert report.count(str(path)) == 1
    assert "Betroffene Dateien: 1" in report


def test_unrecognized_header(tmp_path, monkeypatch):
    monkeypatch.setattr(unsupported_files, "_", lambda text: text)
    entry = unsupported_file(tmp_path / "bad.TB2", b"abcd")
    assert not entry.known_family
    assert "Unbekannter Dateikopf" in format_report([entry])
