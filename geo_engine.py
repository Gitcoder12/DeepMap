"""Coordinate grid and terrain-friction helpers for DeepMap."""

import math
from decimal import Decimal, InvalidOperation, ROUND_FLOOR


def _decimal_value(value, label: str) -> Decimal:
    """Convert a public numeric input without importing binary float noise."""
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a finite numeric value.") from exc
    if not result.is_finite():
        raise ValueError(f"{label} must be a finite numeric value.")
    return result


def generate_grid_hash(lat, lon, precision=1.0):
    """Map coordinates to a deterministic grid cell at the requested precision.

    Decimal arithmetic avoids boundary drift, and the identifier preserves
    enough decimal places to distinguish every cell supported by precision.
    """
    lat_decimal = _decimal_value(lat, "Latitude")
    lon_decimal = _decimal_value(lon, "Longitude")
    precision_decimal = _decimal_value(precision, "Grid precision")

    if not Decimal("-90") <= lat_decimal <= Decimal("90"):
        raise ValueError("Latitude must be between -90 and 90 degrees.")
    if not Decimal("-180") <= lon_decimal <= Decimal("180"):
        raise ValueError("Longitude must be between -180 and 180 degrees.")
    if precision_decimal <= 0:
        raise ValueError("Grid precision must be greater than zero.")

    grid_lat = (
        (lat_decimal / precision_decimal).to_integral_value(rounding=ROUND_FLOOR)
        * precision_decimal
    )
    grid_lon = (
        (lon_decimal / precision_decimal).to_integral_value(rounding=ROUND_FLOOR)
        * precision_decimal
    )

    # Keep the historical one-decimal default format, while retaining all
    # decimal places required by finer or non-power-of-ten grid sizes.
    precision_scale = max(1, -precision_decimal.normalize().as_tuple().exponent)
    quantum = Decimal(1).scaleb(-precision_scale)
    grid_lat = grid_lat.quantize(quantum)
    grid_lon = grid_lon.quantize(quantum)
    return f"{grid_lat:.{precision_scale}f}_{grid_lon:.{precision_scale}f}"


def calculate_terrain_friction(vertical_value, terrain_type):
    """Return the prototype's rule-based terrain-friction estimate."""
    base_friction = 10

    if terrain_type == "🌊 Ocean":
        return base_friction + abs(min(0, vertical_value)) // 100
    if terrain_type == "🏔️ Mountain":
        return base_friction + max(0, vertical_value) // 50
    if terrain_type == "🏜️ Desert":
        return base_friction + max(0, vertical_value) // 10

    return base_friction
