import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tb2.analyzer_resources import inventory_resources, check_resources
from tb2.resource_validation import ResourceIndex
from tb2.resource_paths import RESOURCE_DIRS
from tb2.version import RESOURCE_SCHEMA_VERSION


class InventoryTests(unittest.TestCase):
    def test_inventory_index_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in RESOURCE_DIRS:
                (root / name).mkdir()
            (root / "FNT" / "EVA4.FN3").touch()
            (root / "FNT" / "ABLAGE").mkdir()
            (root / "FNT" / "ABLAGE" / "EVA4.FN3").touch()
            inventory = inventory_resources(root)
            self.assertEqual(inventory["schema"], RESOURCE_SCHEMA_VERSION)
            index = ResourceIndex(inventory)
            self.assertTrue(index.complete)
            refs = check_resources(index, inventory, b"", ["EVA4", "ABLAGE\\EVA4", "LEHR"], [], spans=[])
            self.assertEqual({r["path"]: r["status"] for r in refs},
                             {"EVA4": "found", "ABLAGE\\EVA4": "found", "LEHR": "not_in_catalog"})


if __name__ == "__main__":
    unittest.main()
