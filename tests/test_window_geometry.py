from tb2.window_geometry import valid_size


def test_valid_size():
    assert valid_size([900, 600], (720, 420)) == (900, 600)
    assert valid_size([500, 600], (720, 420)) == (720, 600)


def test_invalid_sizes():
    for value in (None, {}, [1], [True, 500], [800, -1], [800, 1.5], [999999, 500]):
        assert valid_size(value, (720, 420)) == (720, 420)


def test_disabled_at_open_does_not_bind_save_callbacks(monkeypatch):
    from unittest.mock import Mock

    from tb2 import window_geometry

    window = Mock()
    window.minsize.return_value = (720, 420)
    monkeypatch.setattr(window_geometry, "load_option",
                        lambda key, default: False if key == "remember_window_size" else {})
    center = Mock()
    monkeypatch.setattr(window_geometry, "center_window", center)
    window_geometry.remember_window(window, "textfinder")
    center.assert_called_once_with(window, 720, 420, parent=None)
    window.bind.assert_not_called()


def test_resize_caches_preference_and_detects_changes(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from tb2 import window_geometry

    path = tmp_path / "settings.json"
    path.write_text("enabled")
    monkeypatch.setattr(window_geometry, "settings_path", lambda: path)
    enabled = True
    load = Mock(side_effect=lambda key, default: enabled if key == "remember_window_size" else {})
    save = Mock()
    monkeypatch.setattr(window_geometry, "load_option", load)
    monkeypatch.setattr(window_geometry, "save_option", save)
    monkeypatch.setattr(window_geometry, "center_window", Mock())
    window = Mock()
    window.minsize.return_value = (720, 420)
    window.state.return_value = "normal"
    window_geometry.remember_window(window, "textfinder")
    callbacks = {call.args[0]: call.args[1] for call in window.bind.call_args_list}
    configure = callbacks["<Configure>"]
    for width in range(800, 1100):
        configure(SimpleNamespace(widget=window, width=width, height=600))
    assert load.call_count == 2

    enabled = False
    path.write_text("disabled")
    configure(SimpleNamespace(widget=window, width=1200, height=600))
    assert load.call_count == 3
    enabled = True
    path.write_text("enabled again")
    callbacks["<Destroy>"](SimpleNamespace(widget=window))
    save.assert_not_called()

    configure(SimpleNamespace(widget=window, width=1300, height=600))
    callbacks["<Destroy>"](SimpleNamespace(widget=window))
    save.assert_called_once_with("window_sizes", {"textfinder": [1300, 600]})
