from datetime import datetime

from tb2 import export_names


def test_dated_filename():
    now = datetime(2026, 12, 22, 9, 5)
    assert export_names.dated_filename("Referenz", ".json", now=now) == "Referenz-2026-12-22-09-05.json"


def test_export_names(monkeypatch):
    monkeypatch.setattr(export_names, "_", lambda value: value)
    now = datetime(2026, 12, 22, 9, 5)
    assert export_names.export_filename("hits", ".txt", now=now) == "Trefferliste-2026-12-22-09-05.txt"
    assert export_names.export_filename("review", ".txt", now=now) == "Prüfbericht-2026-12-22-09-05.txt"
    assert export_names.export_filename("unsupported", ".txt", now=now) == "Nicht-unterstützte-Dateien-2026-12-22-09-05.txt"
    assert export_names.export_filename("resources", ".json", now=now) == "Ressourcenkatalog-2026-12-22-09-05.json"
