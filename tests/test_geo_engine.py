import unittest

from geo_engine import calculate_terrain_friction, generate_grid_hash


class GenerateGridHashTests(unittest.TestCase):
    def test_maps_positive_coordinates_to_grid_cell(self):
        self.assertEqual(generate_grid_hash(17.4435, 78.3772), "17.0_78.0")

    def test_floors_negative_coordinates(self):
        self.assertEqual(generate_grid_hash(-1.2, -2.3), "-2.0_-3.0")

    def test_custom_precision_is_preserved_in_identifier(self):
        self.assertEqual(generate_grid_hash(17.4, 78.3, precision=0.5), "17.0_78.0")
        self.assertEqual(generate_grid_hash(17.4, 78.3, precision=0.1), "17.4_78.3")
        self.assertEqual(generate_grid_hash(17.4, 78.3, precision=0.25), "17.25_78.25")
        self.assertNotEqual(generate_grid_hash(17.4, 78.3, 0.25), generate_grid_hash(17.6, 78.6, 0.25))

    def test_rejects_out_of_range_coordinates(self):
        for lat, lon in ((91, 78), (17, 181), (-91, 0), (0, -181)):
            with self.subTest(lat=lat, lon=lon), self.assertRaises(ValueError):
                generate_grid_hash(lat, lon)

    def test_rejects_non_positive_or_non_finite_precision(self):
        for precision in (0, -1, float("inf"), float("nan")):
            with self.subTest(precision=precision), self.assertRaises(ValueError):
                generate_grid_hash(17, 78, precision)

    def test_rejects_non_finite_coordinates(self):
        for lat, lon in ((float("nan"), 78), (17, float("inf"))):
            with self.subTest(lat=lat, lon=lon), self.assertRaises(ValueError):
                generate_grid_hash(lat, lon)


class TerrainFrictionTests(unittest.TestCase):
    def test_known_heuristics_are_bounded(self):
        self.assertEqual(calculate_terrain_friction(-4500, "🌊 Ocean"), 55)
        self.assertEqual(calculate_terrain_friction(6200, "🏔️ Mountain"), 100)
        self.assertEqual(calculate_terrain_friction(50, "🏜️ Desert"), 15)

    def test_rejects_unknown_terrain_and_non_numeric_metric(self):
        with self.assertRaises(ValueError):
            calculate_terrain_friction(10, "forest")
        with self.assertRaises(ValueError):
            calculate_terrain_friction("unknown", "🏔️ Mountain")


if __name__ == "__main__":
    unittest.main()
