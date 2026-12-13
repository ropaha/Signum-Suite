from tb2.window_geometry import valid_size


def test_valid_size():
    assert valid_size([900, 600], (720, 420)) == (900, 600)
    assert valid_size([500, 600], (720, 420)) == (720, 600)


def test_invalid_sizes():
    for value in (None, {}, [1], [True, 500], [800, -1], [800, 1.5], [999999, 500]):
        assert valid_size(value, (720, 420)) == (720, 420)
