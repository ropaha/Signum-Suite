import json

from tb2 import settings


def test_settings_history_roundtrip(tmp_path, monkeypatch):
    config = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: config)
    root = tmp_path / "signum"
    for name in ("TBL", "FNT", "STN", "ORN", "BAU"):
        (root / name).mkdir(parents=True)
    folder = root / "TBL" / "archive"
    folder.mkdir()
    config.write_text(json.dumps({"last_folder": str(folder), "language": "en",
                                  "window_sizes": {"textfinder": [900, 600]}}))
    assert settings.load_last_folder() == str(folder)
    assert settings.load_folder_choices() == [str(root / "TBL"), str(folder)]
    assert "last_folder" not in settings.load_settings()
    settings.remember_last_folder(root / "TBL")
    assert settings.load_last_folder() == str(root / "TBL")
    assert settings.load_folder_choices() == [str(root / "TBL"), str(folder)]
    settings.remember_last_folder(folder)
    assert settings.load_last_folder() == str(folder)
    settings.remember_last_folder(root / "FNT")
    assert settings.load_last_folder() == str(folder)
    data = settings.load_settings()
    assert data["language"] == "en"
    assert data["window_sizes"] == {"textfinder": [900, 600]}
    assert "last_folder" not in data
