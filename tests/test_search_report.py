from datetime import datetime
from tb2 import search_report as sr


def test_search_report_snapshot(monkeypatch):
    monkeypatch.setattr(sr, "_", lambda value: value)
    p = sr.SearchParameters(datetime(2026, 12, 22, 9), "3.0.0", "Hagen", "C:/TBL", True, False, True)
    report = sr.SearchReport(p, 20, 10, 2, 1.5, True, ("C:/TBL/Hagen.TB2",))
    text = sr.format_report(report)
    for expected in ("Hagen", "3.0.0", "C:/TBL", "Abgebrochen", "Geprüfte Dateien: 10", "Treffer: 1", "Zugriffsprobleme: 2", "C:/TBL/Hagen.TB2"):
        assert expected in text


def test_empty_search_report(monkeypatch):
    monkeypatch.setattr(sr, "_", lambda value: value)
    p = sr.SearchParameters(datetime(2026, 12, 22), "3.0.0", "X", "C:/TBL", False, True, False)
    assert "Treffer: 0" in sr.format_report(sr.SearchReport(p, 0, 0, 0, 0, False, ()))
