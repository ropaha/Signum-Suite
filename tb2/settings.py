"""Shared per-user settings for the Signum Textfinder tools."""
import json
import logging
import os
import tempfile
from pathlib import Path

from tb2.directory_management import (
    folder_choices, migrate_folder_history, recent_folders, tbl_root, valid_folder,
)

logger = logging.getLogger(__name__)

def settings_path():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config") / "Signum Textfinder" / "settings.json"

def _read_settings_with_origin():
    path = settings_path()
    candidates = (path, path.with_name("TB2-Textfinder.json"),
                  path.parent.parent / "SignumRegressiontester" / "settings.json")
    for candidate in candidates:
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            return {}, False
        return (data, candidate != path) if isinstance(data, dict) else ({}, False)
    return {}, False


def _read_settings():
    return _read_settings_with_origin()[0]


def load_settings():
    data, legacy = _read_settings_with_origin()
    migrated = migrate_directory_settings(data)
    if legacy or migrated != data:
        _write_settings(migrated)
    return migrated


def migrate_directory_settings(data):
    """Consolidate legacy directory keys, preferring the Analyzer root and export folder."""
    result = dict(data)
    result.pop("search_mode", None)
    result.pop("counter_consolidate_fonts", None)
    legacy_folder = result.pop("folder", None)
    if not isinstance(result.get("last_folder"), str) and isinstance(legacy_folder, str):
        result["last_folder"] = legacy_folder
    if not isinstance(result.get("signum_root"), str):
        for key in ("analyzer_resource_root", "resource_folder"):
            value = result.get(key)
            if isinstance(value, str) and value.strip():
                result["signum_root"] = value
                break
    for key in ("analyzer_resource_root", "resource_folder"):
        result.pop(key, None)
    legacy_export = result.pop("regression_json_folder", None)
    if not isinstance(result.get("export_folder"), str) or not result["export_folder"].strip():
        if isinstance(legacy_export, str) and legacy_export.strip():
            result["export_folder"] = legacy_export
    return migrate_folder_history(result)


def _last_folder(data):
    root = data.get("signum_root")
    base = tbl_root(root)
    if base is not None:
        selection = data.get("folder_at_root", {})
        if isinstance(selection, dict) and selection.get(str(base.parent)) is True:
            return str(base)
        recent = recent_folders(root, data.get("folder_history", {}))
        return recent[0] if recent else str(base)
    folder = data.get("last_folder", "")
    return folder if isinstance(folder, str) else ""


def load_last_folder():
    return _last_folder(load_settings())


def load_folder_choices():
    data = load_settings()
    return folder_choices(data.get("signum_root"), data.get("folder_history", {}))


def remember_last_folder(folder):
    data = load_settings()
    root = data.get("signum_root")
    if tbl_root(root) is None:
        return remember_directory("last_folder", folder)
    if valid_folder(root, folder) is not None:
        return save_options({"last_folder": str(folder)})

def load_export_folder():
    folder = load_settings().get("export_folder", "")
    return folder if isinstance(folder, str) and folder and Path(folder).is_dir() else ""

def remember_export_folder(folder):
    remember_directory("export_folder", folder)

def remember_directory(key, folder):
    try:
        folder = Path(folder).resolve()
        path = settings_path().resolve()
        if not folder.is_dir():
            logger.warning("Settings directory does not exist: %s", folder)
            return
        if key == "last_folder" and (path == folder or folder in path.parents):
            logger.warning("Refusing settings ancestor as scan directory: %s", folder)
            return
        save_option(key, str(folder))
    except (OSError, ValueError):
        logger.exception("Could not remember directory for %s", key)

def load_option(key, default):
    value = load_settings().get(key, default)
    if type(value) is not type(default):
        return default
    return value

def bind_option(variable, key):
    variable.trace_add("write", lambda *_: save_option(key, variable.get()))

def save_option(key, value):
    return save_options({key: value})


def save_options(values):
    """Merge settings and replace the JSON file in one atomic write."""
    data = migrate_directory_settings(_read_settings())
    data.update(values)
    root = data.get("signum_root")
    if "last_folder" in values and tbl_root(root) is not None:
        if valid_folder(root, values["last_folder"]) is None:
            return False
    return _write_settings(migrate_directory_settings(data))


def _write_settings(data):
    path = settings_path()
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".settings-", suffix=".tmp", delete=False) as f:
            temporary = Path(f.name)
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
        return True
    except (OSError, ValueError):
        logger.exception("Could not save settings to %s", path)
        return False
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

# Shared defaults for the settings dialog; existing callers retain their defaults.
SETTINGS_DEFAULTS = {
    "last_folder": "",
    "case_sensitive": False,
    "whole_word": True,
    "recursive": True,
    "export_folder": "",
    "signum_root": "",
    "resource_auto_check": True,
    "analyzer_include_ignored": False,
    "analyzer_resource_enabled": False,
    "language": "de-DE",
    "remember_window_size": True,
}


def dialog_settings():
    """Read a consistent snapshot with validated types and defaults."""
    data = load_settings()
    result = {}
    for key, default in SETTINGS_DEFAULTS.items():
        value = _last_folder(data) if key == "last_folder" else data.get(key, default)
        if type(value) is not type(default):
            value = default
        result[key] = value
    return result
