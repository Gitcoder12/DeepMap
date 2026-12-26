"""Deterministic boundary and terrain-friction regression tests for geo_engine."""

import unittest

from config import TERRAIN_DESERT, TERRAIN_MOUNTAIN, TERRAIN_OCEAN
from geo_engine import calculate_terrain_friction, generate_grid_hash


class CoordinateBoundaryTests(unittest.TestCase):
    """Verify equator, poles, dateline, hemisphere, and invalid coordinate handling."""

    def test_equator_and_prime_meridian(self) -> None:
        self.assertEqual(generate_grid_hash(0.0, 0.0), "0.0_0.0")
        self.assertEqual(generate_grid_hash(0, 0), "0.0_0.0")

    def test_poles_and_international_dateline(self) -> None:
        cases = [
            ((90.0, 0.0), "90.0_0.0"),
            ((-90.0, 0.0), "-90.0_0.0"),
            ((0.0, 180.0), "0.0_180.0"),
            ((0.0, -180.0), "0.0_-180.0"),
            ((90.0, 180.0), "90.0_180.0"),
            ((-90.0, -180.0), "-90.0_-180.0"),
            ((0.0, -179.9), "0.0_-180.0"),
            ((0.0, 179.9), "0.0_179.0"),
        ]
        for (lat, lon), expected in cases:
            with self.subTest(lat=lat, lon=lon):
                self.assertEqual(generate_grid_hash(lat, lon), expected)

    def test_all_four_hemispheres_floor_toward_negative_infinity(self) -> None:
        self.assertEqual(generate_grid_hash(12.9, 45.9), "12.0_45.0")
        self.assertEqual(generate_grid_hash(12.9, -45.1), "12.0_-46.0")
        self.assertEqual(generate_grid_hash(-12.1, 45.9), "-13.0_45.0")
        self.assertEqual(generate_grid_hash(-12.1, -45.1), "-13.0_-46.0")

    def test_accepts_numeric_strings(self) -> None:
        self.assertEqual(generate_grid_hash("17.4435", "78.3772"), "17.0_78.0")
        self.assertEqual(generate_grid_hash("-0.5", "-0.5"), "-1.0_-1.0")

    def test_rejects_just_beyond_pole_and_dateline_bounds(self) -> None:
        invalid_coords = [
            (90.0001, 0.0),
            (-90.0001, 0.0),
            (0.0, 180.0001),
            (0.0, -180.0001),
        ]
        for lat, lon in invalid_coords:
            with self.subTest(lat=lat, lon=lon), self.assertRaises(ValueError):
                generate_grid_hash(lat, lon)

    def test_rejects_non_numeric_and_non_finite_inputs(self) -> None:
        bad_calls = [
            ("north", 0.0, 1.0),
            (0.0, "east", 1.0),
            (None, 0.0, 1.0),
            (0.0, None, 1.0),
            (float("inf"), 0.0, 1.0),
            (float("-inf"), 0.0, 1.0),
            (0.0, float("inf"), 1.0),
            (0.0, float("nan"), 1.0),
            (10.0, 20.0, float("inf")),
            (10.0, 20.0, float("nan")),
            (10.0, 20.0, "bad"),
        ]
        for lat, lon, precision in bad_calls:
            with (
                self.subTest(lat=lat, lon=lon, precision=precision),
                self.assertRaises(ValueError),
            ):
                generate_grid_hash(lat, lon, precision=precision)


class TerrainFrictionHeuristicTests(unittest.TestCase):
    """Verify prototype friction heuristics across all configured terrain types."""

    def test_ocean_depth_increases_friction_below_sea_level(self) -> None:
        self.assertEqual(calculate_terrain_friction(-4500, TERRAIN_OCEAN), 55)
        self.assertEqual(calculate_terrain_friction(0, TERRAIN_OCEAN), 10)
        # Positive values (above sea level) do not reduce ocean friction below base.
        self.assertEqual(calculate_terrain_friction(500, TERRAIN_OCEAN), 10)

    def test_mountain_elevation_increases_friction_above_sea_level(self) -> None:
        self.assertEqual(calculate_terrain_friction(2500, TERRAIN_MOUNTAIN), 60)
        self.assertEqual(calculate_terrain_friction(0, TERRAIN_MOUNTAIN), 10)
        self.assertEqual(calculate_terrain_friction(-300, TERRAIN_MOUNTAIN), 10)

    def test_desert_aridity_increases_friction_for_positive_index(self) -> None:
        self.assertEqual(calculate_terrain_friction(50, TERRAIN_DESERT), 15)
        self.assertEqual(calculate_terrain_friction(100, TERRAIN_DESERT), 20)
        self.assertEqual(calculate_terrain_friction(0, TERRAIN_DESERT), 10)
        self.assertEqual(calculate_terrain_friction(-20, TERRAIN_DESERT), 10)


if __name__ == "__main__":
    unittest.main()
