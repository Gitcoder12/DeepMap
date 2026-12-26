"""Contract tests for config.py, locations.json integrity, and CLI flows."""

import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
from unittest.mock import patch

import config
import main
import storage
from geo_engine import generate_grid_hash

REPO_ROOT = Path(__file__).resolve().parent.parent


class ConfigContractTests(unittest.TestCase):
    """Ensure configuration constants and default schema remain valid."""

    def test_terrain_constants_are_distinct_non_empty_strings(self) -> None:
        terrains = [
            config.TERRAIN_OCEAN,
            config.TERRAIN_DESERT,
            config.TERRAIN_MOUNTAIN,
        ]
        for label in terrains:
            self.assertIsInstance(label, str)
            self.assertTrue(label.strip())
        self.assertEqual(len(set(terrains)), 3)

    def test_default_data_is_json_serializable_with_expected_keys(self) -> None:
        self.assertIsInstance(config.DEFAULT_DATA, dict)
        self.assertEqual(config.DEFAULT_DATA["mapped_zones"], {})
        self.assertEqual(config.DEFAULT_DATA["saved_waypoints"], [])
        round_tripped = json.loads(json.dumps(config.DEFAULT_DATA))
        self.assertEqual(round_tripped, config.DEFAULT_DATA)

    def test_ansi_color_constants_are_strings(self) -> None:
        for name in (
            "CLR_DEEP_BLUE",
            "CLR_SAND_GOLD",
            "CLR_ROCK_GRAY",
            "CLR_EMERALD",
            "CLR_RED",
            "CLR_RESET",
        ):
            value = getattr(config, name)
            self.assertIsInstance(value, str)
            self.assertTrue(value.startswith("\033["))


class LocationsDatasetIntegrityTests(unittest.TestCase):
    """Validate bundled legacy reference dataset locations.json without mutating it."""

    def test_locations_json_schema_and_coordinate_bounds(self) -> None:
        dataset_path = REPO_ROOT / "locations.json"
        dataset = json.loads(dataset_path.read_text(encoding="utf-8"))

        for key in ("version", "city", "locations", "resource_types", "score_bands"):
            self.assertIn(key, dataset)

        resource_types = set(dataset["resource_types"])
        self.assertTrue(resource_types)

        seen_ids: set[str] = set()
        for entry in dataset["locations"]:
            loc_id = entry["id"]
            self.assertNotIn(loc_id, seen_ids, f"Duplicate location id: {loc_id}")
            seen_ids.add(loc_id)

            lat = entry["lat"]
            lng = entry["lng"]
            self.assertTrue(math.isfinite(lat) and -90 <= lat <= 90)
            self.assertTrue(math.isfinite(lng) and -180 <= lng <= 180)
            self.assertRegex(generate_grid_hash(lat, lng), r"^-?\d+\.\d+_-?\d+\.\d+$")

            score = entry["cleanliness_score"]
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 100)
            self.assertTrue(set(entry["resources"]).issubset(resource_types))
            self.assertGreaterEqual(entry["reports"], 0)

    def test_score_bands_cover_0_to_100_without_gaps_or_overlaps(self) -> None:
        dataset_path = REPO_ROOT / "locations.json"
        dataset = json.loads(dataset_path.read_text(encoding="utf-8"))

        covered: list[int] = []
        for low, high in dataset["score_bands"].values():
            self.assertLessEqual(low, high)
            covered.extend(range(low, high + 1))

        self.assertEqual(sorted(covered), list(range(101)))


class CliWorkflowTests(unittest.TestCase):
    """Exercise main.py interactive workflows against isolated temporary storage."""

    def test_register_and_scan_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            map_file = Path(tmp) / "deep_map_data.json"
            user_inputs = [
                "1",
                "23.4162",
                "25.6628",
                "2",
                "50",
                "2",
                "23.4162",
                "25.6628",
                "3",
            ]
            stdout = io.StringIO()
            with (
                patch.object(storage, "MAP_FILE", str(map_file)),
                patch("builtins.input", side_effect=user_inputs),
                redirect_stdout(stdout),
            ):
                main.main()

            output = stdout.getvalue()
            self.assertIn("23.0_25.0", output)
            self.assertIn("TERRAIN GRID PROFILE LOCATED", output)
            self.assertIn("15/100", output)

            saved = json.loads(map_file.read_text(encoding="utf-8"))
            self.assertIn("23.0_25.0", saved["mapped_zones"])
            self.assertEqual(
                saved["mapped_zones"]["23.0_25.0"]["terrain"], config.TERRAIN_DESERT
            )
            self.assertEqual(
                saved["mapped_zones"]["23.0_25.0"]["navigation_friction"], 15
            )

    def test_scan_uncharted_coordinates_reports_uncharted(self) -> None:
        data: dict[str, Any] = {"mapped_zones": {}, "saved_waypoints": []}
        stdout = io.StringIO()
        with (
            patch("builtins.input", side_effect=["10.5", "20.5"]),
            redirect_stdout(stdout),
        ):
            main.scan_coordinates(data)

        output = stdout.getvalue()
        self.assertIn("uncharted space", output)
        self.assertIn("10.0_20.0", output)

    def test_invalid_inputs_do_not_mutate_data_or_crash(self) -> None:
        cases = [
            ("non-numeric coords", ["not-a-lat"], "numeric decimal floats"),
            ("invalid layer", ["10.0", "20.0", "9"], "Invalid terrain"),
            ("non-integer metric", ["10.0", "20.0", "1", "deep"], "valid integer"),
        ]
        for label, user_inputs, expected_msg in cases:
            with self.subTest(case=label):
                data: dict[str, Any] = {"mapped_zones": {}, "saved_waypoints": []}
                stdout = io.StringIO()
                with (
                    patch("builtins.input", side_effect=user_inputs),
                    redirect_stdout(stdout),
                ):
                    main.register_deep_zone(data)

                self.assertEqual(data["mapped_zones"], {})
                self.assertIn(expected_msg, stdout.getvalue())

    def test_invalid_menu_choice_then_exit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            map_file = Path(tmp) / "deep_map_data.json"
            stdout = io.StringIO()
            with (
                patch.object(storage, "MAP_FILE", str(map_file)),
                patch("builtins.input", side_effect=["99", "3"]),
                redirect_stdout(stdout),
            ):
                main.main()

            output = stdout.getvalue()
            self.assertIn("Invalid choice", output)
            self.assertIn("Exiting DeepMap", output)


if __name__ == "__main__":
    unittest.main()
