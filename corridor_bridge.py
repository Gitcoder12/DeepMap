"""Sub-surface corridor profiler & SHA-256 `terrain_envelope/v1` exporter for Moledrop.

Connects DeepMap (extreme terrain & sub-surface strata profiling) with Moledrop
(underground pneumatic parcel delivery) so difficult, flood-cut, landslide-prone,
mountain, or arid areas can be served reliably via underground capsules.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Sequence

from geo_engine import calculate_terrain_friction, generate_grid_hash

ENVELOPE_SCHEMA = "terrain_envelope/v1"

STRATA_PROFILES: dict[str, dict[str, float]] = {
    "granite": {"stability": 0.94, "bore_multiplier": 1.35, "recommended_depth_m": 24.0},
    "basalt": {"stability": 0.91, "bore_multiplier": 1.30, "recommended_depth_m": 22.0},
    "sandstone": {"stability": 0.80, "bore_multiplier": 1.05, "recommended_depth_m": 18.0},
    "alluvial_flood": {"stability": 0.62, "bore_multiplier": 1.45, "recommended_depth_m": 28.0},
    "permafrost": {"stability": 0.68, "bore_multiplier": 1.55, "recommended_depth_m": 32.0},
    "karst": {"stability": 0.58, "bore_multiplier": 1.60, "recommended_depth_m": 35.0},
}

# Built-in difficult-area corridors in India where surface parcel roads fail during
# snow, monsoon floods, landslides, or extreme desert heat.
DIFFICULT_INDIA_PRESET: dict[str, Any] = {
    "region": "India Extreme-Terrain & Monsoon Lifeline Network",
    "hubs": [
        {"id": "DM-HYD-CEN", "name": "Hyderabad Ameerpet Base", "lat": 17.4374, "lng": 78.4487, "terrain": "🏜️ Desert", "vertical_metric": 42, "strata": "granite", "capacity_kg": 600, "surface_blocked": False},
        {"id": "DM-HYD-OLD", "name": "Charminar Monsoon Basin", "lat": 17.3616, "lng": 78.4747, "terrain": "🌊 Ocean", "vertical_metric": -120, "strata": "alluvial_flood", "capacity_kg": 350, "surface_blocked": True},
        {"id": "DM-GHAT-VAL", "name": "Western Ghats Landslide Valley", "lat": 17.9237, "lng": 73.6586, "terrain": "🏔️ Mountain", "vertical_metric": 1350, "strata": "basalt", "capacity_kg": 250, "surface_blocked": True},
        {"id": "DM-THAR-OUT", "name": "Thar Arid Medical Outpost", "lat": 26.9157, "lng": 70.9083, "terrain": "🏜️ Desert", "vertical_metric": 88, "strata": "sandstone", "capacity_kg": 220, "surface_blocked": True},
        {"id": "DM-LEH-PASS", "name": "Ladakh High-Altitude Pass", "lat": 34.1526, "lng": 77.5771, "terrain": "🏔️ Mountain", "vertical_metric": 3520, "strata": "permafrost", "capacity_kg": 200, "surface_blocked": True},
    ],
    "corridors": [
        {"from": "DM-HYD-CEN", "to": "DM-HYD-OLD", "tunnel_type": "pneumatic_reinforced", "priority_payloads": ["medicine", "food"]},
        {"from": "DM-HYD-CEN", "to": "DM-GHAT-VAL", "tunnel_type": "pneumatic_mountain", "priority_payloads": ["medicine", "food", "documents"]},
        {"from": "DM-HYD-OLD", "to": "DM-GHAT-VAL", "tunnel_type": "pneumatic_reinforced", "priority_payloads": ["medicine", "small_parcels"]},
        {"from": "DM-GHAT-VAL", "to": "DM-THAR-OUT", "tunnel_type": "pneumatic_deep", "priority_payloads": ["medicine", "food"]},
        {"from": "DM-THAR-OUT", "to": "DM-LEH-PASS", "tunnel_type": "pneumatic_thermal", "priority_payloads": ["medicine", "food", "documents"]},
    ],
}


def _canonicalize_numbers(value: Any) -> Any:
    """Convert whole-number floats (e.g. 24.0) to int so Python and JS SHA-256 match byte-for-byte."""
    if isinstance(value, bool):
        return value
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_canonicalize_numbers(item) for item in value]
    if isinstance(value, dict):
        return {k: _canonicalize_numbers(v) for k, v in value.items()}
    return value


def compute_envelope_digest(payload: dict[str, Any]) -> str:
    """Return canonical SHA-256 hex digest of an envelope excluding `sha256`."""
    body = _canonicalize_numbers({k: v for k, v in payload.items() if k != "sha256"})
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_terrain_envelope(envelope: dict[str, Any]) -> tuple[bool, str]:
    """Verify schema and SHA-256 integrity of a `terrain_envelope/v1`."""
    if not isinstance(envelope, dict) or envelope.get("schema") != ENVELOPE_SCHEMA:
        return False, "invalid terrain_envelope/v1 schema"
    if envelope.get("sha256") != compute_envelope_digest(envelope):
        return False, "SHA-256 digest mismatch"
    return True, "verified"


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometers."""
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    )
    return round(r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def profile_corridor(
    origin: dict[str, Any],
    destination: dict[str, Any],
    *,
    tunnel_type: str = "pneumatic",
    priority_payloads: Sequence[str] = ("medicine", "food"),
) -> dict[str, Any]:
    """Compute sub-surface boring depth, friction, capsule ETA, and feasibility."""
    dist_km = max(1.0, haversine_km(origin["lat"], origin["lng"], destination["lat"], destination["lng"]))
    f_orig = calculate_terrain_friction(origin["vertical_metric"], origin["terrain"])
    f_dest = calculate_terrain_friction(destination["vertical_metric"], destination["terrain"])
    terrain_friction = round((f_orig + f_dest) / 2.0, 2)

    s_orig = STRATA_PROFILES.get(origin.get("strata", "granite"), STRATA_PROFILES["granite"])
    s_dest = STRATA_PROFILES.get(destination.get("strata", "granite"), STRATA_PROFILES["granite"])
    stability = round(min(s_orig["stability"], s_dest["stability"]), 2)
    bore_mult = round((s_orig["bore_multiplier"] + s_dest["bore_multiplier"]) / 2.0, 2)
    depth_m = round(max(s_orig["recommended_depth_m"], s_dest["recommended_depth_m"]), 1)

    # Pneumatic capsule nominal speed ~120 km/h (2.0 km/min), slowed modestly by deep/high-friction curves
    effective_speed_km_per_min = max(0.8, 2.0 - min(0.9, terrain_friction / 140.0))
    avg_time_min = round(dist_km / effective_speed_km_per_min, 2)
    energy_kwh_per_kg = round((dist_km * 0.045) * bore_mult, 3)

    surface_blocked = bool(origin.get("surface_blocked")) or bool(destination.get("surface_blocked"))
    if surface_blocked:
        feasibility = "surface_blocked_tunnel_required"
    elif stability >= 0.85:
        feasibility = "optimal"
    elif stability >= 0.70:
        feasibility = "viable"
    else:
        feasibility = "reinforced_bore"

    return {
        "from": origin["id"],
        "to": destination["id"],
        "distance_km": dist_km,
        "tunnel_type": tunnel_type,
        "avg_time_min": avg_time_min,
        "terrain_friction": terrain_friction,
        "strata_stability": stability,
        "recommended_depth_m": depth_m,
        "bore_difficulty_multiplier": bore_mult,
        "energy_kwh_per_kg": energy_kwh_per_kg,
        "surface_blocked": surface_blocked,
        "feasibility": feasibility,
        "priority_payloads": list(priority_payloads),
    }


def build_terrain_envelope(
    spec: dict[str, Any] = DIFFICULT_INDIA_PRESET,
    *,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build a SHA-256 sealed `terrain_envelope/v1` ready for Moledrop ingestion."""
    hub_map: dict[str, dict[str, Any]] = {}
    enriched_hubs: list[dict[str, Any]] = []
    for raw_hub in spec["hubs"]:
        grid_id = generate_grid_hash(raw_hub["lat"], raw_hub["lng"], precision=0.5)
        friction = calculate_terrain_friction(raw_hub["vertical_metric"], raw_hub["terrain"])
        hub = {
            **raw_hub,
            "grid_id": grid_id,
            "navigation_friction": friction,
            "active": raw_hub.get("active", True),
            "type": "central" if raw_hub.get("capacity_kg", 0) >= 500 else "difficult_terminal",
        }
        hub_map[hub["id"]] = hub
        enriched_hubs.append(hub)

    corridors: list[dict[str, Any]] = []
    for edge in spec["corridors"]:
        orig = hub_map[edge["from"]]
        dest = hub_map[edge["to"]]
        corridors.append(
            profile_corridor(
                orig,
                dest,
                tunnel_type=edge.get("tunnel_type", "pneumatic"),
                priority_payloads=edge.get("priority_payloads", ["medicine", "food"]),
            )
        )

    blocked_hubs = sum(1 for h in enriched_hubs if h.get("surface_blocked"))
    timestamp = generated_at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    envelope: dict[str, Any] = {
        "schema": ENVELOPE_SCHEMA,
        "source": "deepmap",
        "generated_at": timestamp,
        "region": spec.get("region", "Custom Extreme Terrain"),
        "hubs": enriched_hubs,
        "corridors": corridors,
        "metrics": {
            "hub_count": len(enriched_hubs),
            "corridor_count": len(corridors),
            "surface_blocked_hubs": blocked_hubs,
            "max_friction": max((c["terrain_friction"] for c in corridors), default=0),
        },
    }
    envelope["sha256"] = compute_envelope_digest(envelope)
    return envelope


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="DeepMap extreme-terrain sub-surface corridor profiler (terrain_envelope/v1)."
    )
    parser.add_argument("--preset", default="difficult-india", choices=("difficult-india",))
    parser.add_argument("--spec", type=Path, default=None, help="Optional custom hub/corridor JSON spec.")
    parser.add_argument("--out", type=Path, default=None, help="Optional path to write terrain_envelope/v1 JSON.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8")) if args.spec else DIFFICULT_INDIA_PRESET
        envelope = build_terrain_envelope(spec)
        rendered = json.dumps(envelope, indent=2, ensure_ascii=False)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(rendered + "\n", encoding="utf-8")
        else:
            print(rendered)
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"deepmap-corridor: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
