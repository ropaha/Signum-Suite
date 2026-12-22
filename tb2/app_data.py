"""One-time, non-destructive migration of shared application data."""
import json
import os
import shutil
import tempfile
from pathlib import Path

from tb2.version import RESOURCE_SCHEMA_VERSION


def app_data_directory():
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config")
    destination = base / "Signum Suite"
    legacy = base / "Signum Textfinder"
    if destination.exists() or not legacy.is_dir():
        return destination
    # Stage beside the destination so publication is an atomic rename.
    # A concurrent winner is authoritative; never merge into its directory.
    with tempfile.TemporaryDirectory(prefix=".signum-suite-migration-", dir=base) as temporary:
        stage = Path(temporary) / "data"
        stage.mkdir()
        for name in ("settings.json", "TB2-Textfinder.json", "TB2-Ignore.json", "resources.json"):
            source = legacy / name
            if not source.is_file():
                continue
            if name == "resources.json":
                try:
                    catalog = json.loads(source.read_text(encoding="utf-8"))
                except (ValueError, UnicodeError):
                    continue
                if not isinstance(catalog, dict) or catalog.get("schema") != RESOURCE_SCHEMA_VERSION:
                    continue
            shutil.copyfile(source, stage / name)
        if destination.exists():
            return destination
        try:
            stage.rename(destination)
        except OSError:
            if not destination.is_dir():
                raise
    return destination
