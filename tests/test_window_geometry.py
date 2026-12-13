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
