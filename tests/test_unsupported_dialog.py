from unittest.mock import Mock

from tb2 import unsupported_dialog


def test_save_report_utf8(tmp_path, monkeypatch):
    target = tmp_path / "report.txt"
    monkeypatch.setattr(unsupported_dialog.filedialog, "asksaveasfilename",
                        lambda **kwargs: str(target))
    monkeypatch.setattr(unsupported_dialog, "load_export_folder", lambda: "")
    remember = Mock()
    monkeypatch.setattr(unsupported_dialog, "remember_export_folder", remember)
    assert unsupported_dialog.save_report(None, "Müller\\Datei.TBL\n")
    assert target.read_text(encoding="utf-8") == "Müller\\Datei.TBL\n"
    remember.assert_called_once_with(str(tmp_path))


def test_cancel_save(monkeypatch):
    monkeypatch.setattr(unsupported_dialog.filedialog, "asksaveasfilename",
                        lambda **kwargs: "")
    monkeypatch.setattr(unsupported_dialog, "load_export_folder", lambda: "")
    remember = Mock()
    monkeypatch.setattr(unsupported_dialog, "remember_export_folder", remember)
    assert not unsupported_dialog.save_report(None, "report")
    remember.assert_not_called()


def test_save_error(tmp_path, monkeypatch):
    monkeypatch.setattr(unsupported_dialog.filedialog, "asksaveasfilename",
                        lambda **kwargs: str(tmp_path))
    monkeypatch.setattr(unsupported_dialog, "load_export_folder", lambda: "")
    error = Mock()
    remember = Mock()
    monkeypatch.setattr(unsupported_dialog.messagebox, "showerror", error)
    monkeypatch.setattr(unsupported_dialog, "remember_export_folder", remember)
    assert not unsupported_dialog.save_report(None, "report")
    error.assert_called_once()
    remember.assert_not_called()


def test_empty_dialog():
    assert unsupported_dialog.show_unsupported_files(None, []) is None
