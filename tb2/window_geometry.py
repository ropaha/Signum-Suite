"""Persist independent normal window sizes, never screen positions."""
from tb2.settings import load_option, save_option, settings_path
from tb2.window_position import center_window


def valid_size(value, minimum):
    if (isinstance(value, (list, tuple)) and len(value) == 2
            and all(type(n) is int and 0 < n <= 32767 for n in value)):
        return tuple(max(n, m) for n, m in zip(value, minimum))
    return tuple(minimum)


def settings_revision():
    """Detect settings replacement without parsing JSON on resize."""
    path = settings_path()
    for candidate in (path, path.parent.parent / "SignumRegressiontester" / "settings.json"):
        try:
            stat = candidate.stat()
            return (candidate, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino)
        except FileNotFoundError:
            continue
        except OSError:
            return None
    return ()


def remember_window(window, key, *, parent=None):
    minimum = window.minsize()
    sizes = load_option("window_sizes", {})
    revision = settings_revision()
    enabled = load_option("remember_window_size", True)
    size = valid_size(sizes.get(key), minimum) if enabled else minimum
    center_window(window, *size, parent=parent)
    if not enabled:
        return
    normal_size = size
    changed = False

    def configured(event):
        nonlocal normal_size, changed, enabled, revision
        if event.widget is window and window.state() == "normal":
            if event.width >= minimum[0] and event.height >= minimum[1]:
                new_size = (event.width, event.height)
                if new_size != normal_size:
                    normal_size = new_size
                    current_revision = settings_revision()
                    if current_revision is None or current_revision != revision:
                        enabled = load_option("remember_window_size", True)
                        revision = current_revision
                    changed = enabled

    def destroyed(event):
        if event.widget is window and changed and load_option("remember_window_size", True):
            current = load_option("window_sizes", {})
            current[key] = list(normal_size)
            save_option("window_sizes", current)

    window.bind("<Configure>", configured, add="+")
    window.bind("<Destroy>", destroyed, add="+")
