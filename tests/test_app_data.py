import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from tb2 import app_data
from tb2.version import RESOURCE_SCHEMA_VERSION


def legacy_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    legacy = tmp_path / "Signum Textfinder"
    legacy.mkdir()
    return legacy


def test_migration(tmp_path, monkeypatch):
    legacy = legacy_dir(tmp_path, monkeypatch)
    files = {"settings.json": '{"language": "en"}',
             "TB2-Ignore.json": '{"schema": 1, "files": {}, "imported": []}',
             "resources.json": json.dumps({"schema": RESOURCE_SCHEMA_VERSION})}
    for name, value in files.items():
        (legacy / name).write_text(value)
    (legacy / "help").mkdir()
    (legacy / "help" / "old.html").write_text("old")
    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = list(pool.map(lambda _: app_data.app_data_directory(), range(8)))
    destination = tmp_path / "Signum Suite"
    assert all(path == destination for path in paths)
    for name, value in files.items():
        assert (destination / name).read_text() == value
        assert (legacy / name).read_text() == value
    assert not (destination / "help").exists()
    assert (legacy / "help" / "old.html").exists()


def test_existing_destination_wins(tmp_path, monkeypatch):
    legacy = legacy_dir(tmp_path, monkeypatch)
    (legacy / "settings.json").write_text("old")
    destination = tmp_path / "Signum Suite"
    destination.mkdir()
    (destination / "settings.json").write_text("new")
    assert app_data.app_data_directory() == destination
    assert (destination / "settings.json").read_text() == "new"


def test_failed_copy_can_retry(tmp_path, monkeypatch):
    legacy = legacy_dir(tmp_path, monkeypatch)
    (legacy / "TB2-Textfinder.json").write_text("{}")
    with monkeypatch.context() as patch:
        def fail(*args):
            raise OSError("copy failed")
        patch.setattr(app_data.shutil, "copyfile", fail)
        with pytest.raises(OSError):
            app_data.app_data_directory()
    assert not (tmp_path / "Signum Suite").exists()
    assert (app_data.app_data_directory() / "TB2-Textfinder.json").read_text() == "{}"


def test_incompatible_catalog_not_migrated(tmp_path, monkeypatch):
    legacy = legacy_dir(tmp_path, monkeypatch)
    (legacy / "resources.json").write_text('{"schema": 0}')
    assert not (app_data.app_data_directory() / "resources.json").exists()
    assert (legacy / "resources.json").exists()


def test_fresh_install(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert app_data.app_data_directory() == tmp_path / "Signum Suite"
