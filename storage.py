"""Atomic JSON persistence for DeepMap's local prototype data."""

import json
import os
import tempfile
from config import DEFAULT_DATA

MAP_FILE = "deep_map_data.json"


def _empty_data():
    return json.loads(json.dumps(DEFAULT_DATA))


def _validate_data(data):
    if not isinstance(data, dict):
        raise ValueError("Map data must be a JSON object.")
    if not isinstance(data.get("mapped_zones", {}), dict):
        raise ValueError("'mapped_zones' must be a JSON object.")
    if not isinstance(data.get("saved_waypoints", []), list):
        raise ValueError("'saved_waypoints' must be a JSON array.")
    return {
        "mapped_zones": data.get("mapped_zones", {}),
        "saved_waypoints": data.get("saved_waypoints", []),
    }


def load_map_data():
    """Load valid map data; surface corruption instead of silently erasing it."""
    if not os.path.exists(MAP_FILE):
        return _empty_data()
    try:
        with open(MAP_FILE, "r", encoding="utf-8") as source:
            data = json.load(source)
    except (json.JSONDecodeError, OSError) as exc:
        raise ValueError(f"Could not safely load {MAP_FILE}: {exc}") from exc
    return _validate_data(data)


def save_map_data(data):
    """Atomically persist map data in the same directory as the destination."""
    payload = _validate_data(data)
    destination = os.path.abspath(MAP_FILE)
    directory = os.path.dirname(destination)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=directory, prefix=".deepmap-", suffix=".tmp",
            delete=False
        ) as target:
            temporary_path = target.name
            json.dump(payload, target, indent=2, ensure_ascii=False)
            target.write("\n")
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary_path, destination)
    except OSError:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise
