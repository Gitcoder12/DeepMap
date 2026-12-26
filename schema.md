# DeepMap Data Schema

This document describes the two data formats currently present in the repository. They serve different purposes and are not interchangeable.

## Runtime map file: `deep_map_data.json`

The CLI creates this file in the current working directory when a zone is saved. If it does not exist, `storage.py` starts from the following structure:

```json
{
  "mapped_zones": {},
  "saved_waypoints": []
}
```

### `mapped_zones`

An object keyed by a grid identifier generated from latitude and longitude, for example `"17.0_78.0"`. Each value contains:

| Field | Type | Meaning |
|---|---|---|
| `latitude` | number | Latitude in decimal degrees, from `-90` to `90` |
| `longitude` | number | Longitude in decimal degrees, from `-180` to `180` |
| `terrain` | string | Exact configured terrain label from `config.py`: `"🌊 Ocean"`, `"🏜️ Desert"`, or `"🏔️ Mountain"` |
| `vertical_metric` | integer | User-supplied terrain metric; units depend on `terrain` (see below) |
| `navigation_friction` | number | Prototype heuristic estimate returned by `calculate_terrain_friction` |

Grid precision defaults to one degree (`precision=1.0`), flooring each coordinate to its cell origin. This is a coarse grouping mechanism, not a navigation-grade spatial index.

#### Terrain metrics and prototype friction heuristic

`calculate_terrain_friction(vertical_value, terrain_type)` starts from `base_friction = 10` and adds a simple integer-division term:

| `terrain` constant | Prompted `vertical_metric` meaning | Prototype heuristic term |
|---|---|---|
| `"🌊 Ocean"` (`TERRAIN_OCEAN`) | Depth in meters below sea level (negative integer, e.g. `-4500`) | `10 + abs(min(0, vertical_metric)) // 100` |
| `"🏜️ Desert"` (`TERRAIN_DESERT`) | Aridity / heat index score (prompted `1–100`) | `10 + max(0, vertical_metric) // 10` |
| `"🏔️ Mountain"` (`TERRAIN_MOUNTAIN`) | Peak elevation in meters above sea level (e.g. `6200`) | `10 + max(0, vertical_metric) // 50` |

> Note: Although the CLI displays friction as `<value>/100`, the score is a rough prototype heuristic rather than a calibrated physical or safety measurement.

#### Example `deep_map_data.json`

```json
{
  "mapped_zones": {
    "23.0_25.0": {
      "latitude": 23.4162,
      "longitude": 25.6628,
      "terrain": "🏜️ Desert",
      "vertical_metric": 50,
      "navigation_friction": 15
    }
  },
  "saved_waypoints": []
}
```

### `saved_waypoints`

An array reserved by the current default data structure. The CLI does not yet read or write waypoint records.

## Bundled reference file: `locations.json`

This is a legacy sample dataset and is not loaded by the current terminal workflow. Its top-level fields are:

| Field | Type | Meaning |
|---|---|---|
| `version` | string | Dataset format version |
| `city` | string | Dataset's example city |
| `locations` | array | Sample location records |
| `resource_types` | string array | Supported resource labels in the legacy dataset |
| `score_bands` | object | Illustrative cleanliness-score ranges (`excellent`, `good`, `average`, `poor`) covering `0–100` |

Each legacy location includes `id`, `name`, `lat`, `lng`, `cleanliness_score`, `last_updated`, `resources`, and `reports`. Note that `locations.json` uses abbreviated `lat` / `lng` keys, whereas `deep_map_data.json` uses `latitude` / `longitude`.

## Limitations

All terrain-friction values and bundled location records are illustrative. DeepMap does not obtain live elevation, bathymetry, weather, hazard, or route data and must not be used as a navigation or safety system.
