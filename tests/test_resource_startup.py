from unittest.mock import Mock, patch

from tb2.resource_startup import startup_resources, switch_resource_root


def test_root_switch_preserves_catalog_on_failed_settings_save(tmp_path):
    path = tmp_path / "resources.json"
    path.write_bytes(b"old")

    def refresh(parent, root, *, force, path):
        path.write_bytes(b"new")
        return True

    with patch("tb2.resource_startup.catalog_path", return_value=path), \
         patch("tb2.resource_startup.run_resource_refresh", side_effect=refresh), \
         patch("tb2.resource_startup.messagebox.showerror"):
        assert not switch_resource_root(Mock(), "new", lambda: False)
        assert path.read_bytes() == b"old"
        assert switch_resource_root(Mock(), "new", lambda: True)
        assert path.read_bytes() == b"new"


def test_cancelled_root_switch_never_saves_settings(tmp_path):
    path = tmp_path / "resources.json"
    path.write_bytes(b"old")
    save = Mock()
    with patch("tb2.resource_startup.catalog_path", return_value=path), \
         patch("tb2.resource_startup.run_resource_refresh", return_value=False):
        assert not switch_resource_root(Mock(), "new", save)
    save.assert_not_called()
    assert path.read_bytes() == b"old"


def test_startup_requires_matching_catalog_after_cancel(tmp_path):
    parent = Mock()
    root = str(tmp_path.resolve())
    with patch("tb2.resource_startup.load_option", side_effect=lambda key, default: root if key == "signum_root" else True), \
         patch("tb2.resource_startup.validate_directory", return_value=True), \
         patch("tb2.resource_startup.run_resource_refresh", return_value=False), \
         patch("tb2.resource_startup.load_catalog") as load, \
         patch("tb2.resource_startup.messagebox.showwarning") as warn:
        load.return_value = None
        assert not startup_resources(parent)
        load.return_value = {"errors": [], "resource_root": root}
        assert startup_resources(parent)
        warn.assert_called_once()
        load.return_value = {"errors": [], "resource_root": root + "-other"}
        assert not startup_resources(parent)
