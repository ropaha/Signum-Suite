from tb2.directory_management import (
    add_recent_folder, folder_choices, migrate_folder_history, recent_folders,
    root_from_folder, valid_folder,
)


def make_root(path):
    for name in ("tbl", "FNT", "STN", "ORN", "BAU"):
        (path / name).mkdir(parents=True)
    return path


def test_history_limit_and_root_isolation(tmp_path):
    root = make_root(tmp_path / "one")
    other = make_root(tmp_path / "two")
    histories = {}
    for i in range(12):
        folder = root / "tbl" / str(i)
        folder.mkdir()
        histories = add_recent_folder(root, folder, histories)
    assert len(recent_folders(root, histories)) == 10
    assert folder_choices(root, histories)[0] == str(root / "tbl")
    assert folder_choices(other, histories) == [str(other / "tbl")]
    histories = add_recent_folder(root, root / "tbl" / "5", histories)
    assert recent_folders(root, histories)[0] == str(root / "tbl" / "5")
    assert len(recent_folders(root, histories)) == 10
    assert add_recent_folder(root, other / "tbl", histories) == histories
    assert add_recent_folder(root, root / "tbl", histories) == histories


def test_migration(tmp_path):
    root = make_root(tmp_path / "one")
    folder = root / "tbl" / "archive"
    folder.mkdir()
    assert root_from_folder(str(folder)) == root
    result = migrate_folder_history({"last_folder": str(folder), "language": "de"})
    assert result["signum_root"] == str(root)
    assert result["language"] == "de"
    assert "last_folder" not in result
    assert recent_folders(root, result["folder_history"]) == [str(folder)]
    assert migrate_folder_history(result) == result


def test_unavailable_root_and_invalid_history(tmp_path):
    root = make_root(tmp_path / "one")
    legacy = {"signum_root": str(tmp_path / "missing"), "last_folder": str(root / "tbl")}
    assert migrate_folder_history(legacy) == legacy
    assert valid_folder(root, root / "FNT") is None
    assert recent_folders(root, {str(root): [None, 42, str(root / "tbl" / "missing")]}) == []
