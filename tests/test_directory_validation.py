import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tb2.directory_validation import missing_root_directories, validate_directory


class DirectoryValidationTests(unittest.TestCase):
    def test_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("tbl", "Fnt", "STN", "bau"):
                (root / name).mkdir()
            (root / "ORN").touch()
            self.assertEqual(missing_root_directories(root), ("ORN",))
            (root / "ORN").unlink()
            (root / "ORN").mkdir()
            self.assertEqual(missing_root_directories(root), ())

    def test_headless_imports(self):
        subprocess.run([sys.executable, "-c",
                        "import sys; sys.modules[\"tkinter\"] = None; "
                        "import tb2.settings, tb2.directory_management, "
                        "tb2.resource_catalog, tb2.font_consolidation"], check=True)

    @patch("tkinter.messagebox.showerror")
    def test_invalid_selection(self, error):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(validate_directory(None, tmp, "signum_root"))
            self.assertFalse(validate_directory(None, tmp, "last_folder"))
            self.assertEqual(error.call_count, 2)
