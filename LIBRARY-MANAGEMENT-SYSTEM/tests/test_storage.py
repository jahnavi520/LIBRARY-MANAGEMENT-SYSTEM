import unittest
import json
import tempfile
from pathlib import Path
from src.storage import safe_load_json, atomic_write_json


class TestStorage(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_path = Path(self.temp_dir.name) / "test_data.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_missing_file_auto_initialization(self):
        self.assertFalse(self.test_path.exists())
        data, corrupted = safe_load_json(self.test_path, list)
        self.assertEqual(data, [])
        self.assertFalse(corrupted)
        self.assertTrue(self.test_path.exists())

    def test_corrupted_file_auto_recovery(self):
        with open(self.test_path, "w", encoding="utf-8") as f:
            f.write("{ broken json ...")

        data, corrupted = safe_load_json(self.test_path, list)
        self.assertEqual(data, [])
        self.assertTrue(corrupted)

        backups = list(Path(self.temp_dir.name).glob("corrupted_*.bak"))
        self.assertGreater(len(backups), 0)

    def test_atomic_write_json(self):
        payload = [{"id": "1", "name": "Item A"}]
        atomic_write_json(self.test_path, payload)
        with open(self.test_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, payload)


if __name__ == "__main__":
    unittest.main()
