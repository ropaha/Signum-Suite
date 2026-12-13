"""Root-scoped directory history and migration, independent of GUI state."""
from pathlib import Path

from tb2.directory_validation import missing_root_directories

HISTORY_LIMIT = 10


def tbl_root(root):
    if not isinstance(root, (str, Path)) or not str(root).strip():
        return None
    try:
        path = Path(root).resolve()
        if missing_root_directories(path):
            return None
        return next((p for p in path.iterdir()
                     if p.name.casefold() == "tbl" and p.is_dir()), None)
    except (OSError, ValueError, RuntimeError):
        return None


def root_from_folder(folder):
    if not isinstance(folder, str) or not folder.strip():
        return None
    try:
        path = Path(folder).resolve()
        if not path.is_dir():
            return None
        for candidate in (path, *path.parents):
            if candidate.name.casefold() == "tbl" and tbl_root(candidate.parent) == candidate:
                return candidate.parent
    except (OSError, ValueError, RuntimeError):
        pass
    return None


def valid_folder(root, folder):
    base = tbl_root(root)
    if base is None or not isinstance(folder, (str, Path)) or not str(folder).strip():
        return None
    try:
        path = Path(folder).resolve()
        if path.is_dir() and path.is_relative_to(base):
            return path
    except (OSError, ValueError, RuntimeError):
        pass
    return None


def history_key(root):
    base = tbl_root(root)
    return str(base.parent) if base is not None else None


def recent_folders(root, histories):
    key = history_key(root)
    if key is None or not isinstance(histories, dict):
        return []
    entries = histories.get(key, [])
    if not isinstance(entries, list):
        return []
    base = tbl_root(root)
    result = []
    for entry in entries:
        path = valid_folder(root, entry)
        if path is not None and path != base and path not in result:
            result.append(path)
        if len(result) == HISTORY_LIMIT:
            break
    return [str(path) for path in result]


def folder_choices(root, histories):
    base = tbl_root(root)
    return [str(base), *recent_folders(root, histories)] if base is not None else []


def add_recent_folder(root, folder, histories):
    result = dict(histories) if isinstance(histories, dict) else {}
    key = history_key(root)
    path = valid_folder(root, folder)
    if key is None or path is None or path == tbl_root(root):
        return result
    entries = recent_folders(root, result)
    result[key] = [str(path), *(entry for entry in entries if Path(entry) != path)][:HISTORY_LIMIT]
    return result


def migrate_folder_history(data):
    """Preserve legacy values until a valid root can be resolved."""
    result = dict(data)
    root = result.get("signum_root")
    legacy = result.get("last_folder")
    if "last_folder" not in result:
        return result
    if not root:
        inferred = root_from_folder(legacy)
        if inferred is not None:
            root = str(inferred)
    key = history_key(root)
    if key is None:
        return result
    result["signum_root"] = key
    histories = result.get("folder_history", {})
    if valid_folder(key, legacy) is not None:
        result["folder_history"] = add_recent_folder(key, legacy, histories)
        selection = result.get("folder_at_root", {})
        selection = dict(selection) if isinstance(selection, dict) else {}
        selection[key] = valid_folder(key, legacy) == tbl_root(key)
        result["folder_at_root"] = selection
        result.pop("last_folder", None)
    return result
