"""Tests for DeepMap sub-surface corridor profiler and terrain_envelope/v1 bridge."""

from __future__ import annotations

import json
from pathlib import Path

from corridor_bridge import (
    ENVELOPE_SCHEMA,
    build_terrain_envelope,
    compute_envelope_digest,
    main,
    verify_terrain_envelope,
)


def test_build_terrain_envelope_profiles_difficult_india_and_seals_sha256() -> None:
    env = build_terrain_envelope()
    assert env["schema"] == ENVELOPE_SCHEMA
    assert env["source"] == "deepmap"
    assert env["metrics"]["hub_count"] == 5
    assert env["metrics"]["corridor_count"] == 5
    assert env["metrics"]["surface_blocked_hubs"] >= 4
    assert all(c["recommended_depth_m"] >= 18.0 for c in env["corridors"])
    assert verify_terrain_envelope(env) == (True, "verified")

    tampered = dict(env)
    tampered["region"] = "tampered"
    ok, reason = verify_terrain_envelope(tampered)
    assert not ok
    assert "SHA-256" in reason


def test_cli_exports_verified_terrain_envelope(tmp_path: Path) -> None:
    out = tmp_path / "deepmap-terrain.json"
    code = main(["--preset", "difficult-india", "--out", str(out)])
    assert code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["schema"] == ENVELOPE_SCHEMA
    assert payload["sha256"] == compute_envelope_digest(payload)
