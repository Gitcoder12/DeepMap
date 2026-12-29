"""Coordinate grid and terrain-friction helpers for DeepMap."""

from decimal import Decimal, InvalidOperation, ROUND_FLOOR
import math

TERRAIN_TYPES = {"🌊 Ocean", "🏔️ Mountain", "🏜️ Desert"}


def _decimal(value, label):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be numeric.") from exc
    if not number.is_finite():
        raise ValueError(f"{label} must be finite.")
    return number


def generate_grid_hash(lat, lon, precision=1.0):
    """Return a stable cell ID at the requested positive grid precision.

    Decimal arithmetic avoids binary-float boundary drift. IDs retain enough
    decimal places to distinguish cells for precisions such as 0.25 or 0.125.
    """
    latitude = _decimal(lat, "Latitude")
    longitude = _decimal(lon, "Longitude")
    cell_size = _decimal(precision, "Grid precision")

    if not Decimal("-90") <= latitude <= Decimal("90"):
        raise ValueError("Latitude must be between -90 and 90 degrees.")
    if not Decimal("-180") <= longitude <= Decimal("180"):
        raise ValueError("Longitude must be between -180 and 180 degrees.")
    if cell_size <= 0:
        raise ValueError("Grid precision must be greater than zero.")

    def cell_origin(coordinate):
        return (coordinate / cell_size).to_integral_value(rounding=ROUND_FLOOR) * cell_size

    grid_lat = cell_origin(latitude)
    grid_lon = cell_origin(longitude)
    places = max(1, -cell_size.normalize().as_tuple().exponent)
    quantum = Decimal(1).scaleb(-places)
    return f"{grid_lat.quantize(quantum):.{places}f}_{grid_lon.quantize(quantum):.{places}f}"


def calculate_terrain_friction(vertical_value, terrain_type):
    """Return a clearly heuristic, bounded prototype friction indicator.

    This is not a measured hazard score or a navigation recommendation.
    """
    metric = _decimal(vertical_value, "Terrain metric")
    if terrain_type not in TERRAIN_TYPES:
        raise ValueError(f"Unsupported terrain type: {terrain_type!r}")

    if terrain_type == "🌊 Ocean":
        estimate = Decimal(10) + abs(min(Decimal(0), metric)) // Decimal(100)
    elif terrain_type == "🏔️ Mountain":
        estimate = Decimal(10) + max(Decimal(0), metric) // Decimal(50)
    else:
        estimate = Decimal(10) + max(Decimal(0), metric) // Decimal(10)
    return int(min(Decimal(100), estimate))
