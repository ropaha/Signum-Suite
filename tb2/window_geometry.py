"""Persist independent normal window sizes, never screen positions."""
from tb2.settings import load_option, save_option
from tb2.window_position import center_window


def valid_size(value, minimum):
    if (isinstance(value, (list, tuple)) and len(value) == 2
            and all(type(n) is int and 0 < n <= 32767 for n in value)):
        return tuple(max(n, m) for n, m in zip(value, minimum))
    return tuple(minimum)


def remember_window(window, key, *, parent=None):
    minimum = window.minsize()
    sizes = load_option("window_sizes", {})
    enabled = load_option("remember_window_size", True)
    size = valid_size(sizes.get(key), minimum) if enabled else minimum
    center_window(window, *size, parent=parent)
    if not enabled:
        return
    normal_size = size
    changed = False

    def configured(event):
        nonlocal normal_size, changed
        if event.widget is window and window.state() == "normal":
            if event.width >= minimum[0] and event.height >= minimum[1]:
                new_size = (event.width, event.height)
                if new_size != normal_size:
                    normal_size = new_size
                    changed = load_option("remember_window_size", True)

    def destroyed(event):
        if event.widget is window and changed and load_option("remember_window_size", True):
            current = load_option("window_sizes", {})
            current[key] = list(normal_size)
            save_option("window_sizes", current)

    window.bind("<Configure>", configured, add="+")
    window.bind("<Destroy>", destroyed, add="+")
