import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import storage


class StorageTests(unittest.TestCase):
    def test_round_trip_is_json_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "map.json"
            data = {"mapped_zones": {"17.0_78.0": {"terrain": "mountain"}}, "saved_waypoints": []}
            with patch.object(storage, "MAP_FILE", str(target)):
                storage.save_map_data(data)
                self.assertEqual(storage.load_map_data(), data)

    def test_corrupt_file_is_not_silently_replaced_with_empty_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "map.json"
            target.write_text("{broken", encoding="utf-8")
            with patch.object(storage, "MAP_FILE", str(target)):
                with self.assertRaisesRegex(ValueError, "Could not safely load"):
                    storage.load_map_data()
            self.assertEqual(target.read_text(encoding="utf-8"), "{broken")

    def test_rejects_invalid_data_shape(self):
        with self.assertRaisesRegex(ValueError, "mapped_zones"):
            storage.save_map_data({"mapped_zones": [], "saved_waypoints": []})


if __name__ == "__main__":
    unittest.main()
