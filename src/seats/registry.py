"""Derive every Seat record from the canonical entity register."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.entities.platform import LOCATION_ABBREVS, PLATFORM_ENTITIES, get_seats

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "config" / "schemas" / "seat_metadata.json"
SEATS_DIR = ROOT / "locations"

# Only the pairs the owner's Seat Metadata specification (2026-12-26) states.
# The rest stay null until the Location register is supplied; an invented
# number would be cited as if it were real.
LOCATION_IDS = {
    "Luminous": "LOC-002",
    "The Basement": "LOC-018",
    "The Observatory": "LOC-020",
    "The Spark": "LOC-025",
}


def load_schema() -> dict[str, Any]:
    try:
        return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"cannot load the Seat schema at {SCHEMA_PATH}: {exc}") from exc


def build_seats() -> dict[Path, dict[str, Any]]:
    """Every Seat, vacant, keyed by the file it belongs in."""
    seats: dict[Path, dict[str, Any]] = {}
    for name, entity in PLATFORM_ENTITIES.items():
        abbrev = LOCATION_ABBREVS[name]
        for number, seat in enumerate(get_seats(name), start=1):
            suffix = f"{abbrev}-{number:03d}"
            record = {
                "schema_version": "1.0.0",
                "seat_id": f"SEAT-{suffix}",
                "harness_id": f"HRN-{suffix}-ALPHA",
                "location_ref": {
                    "location_id": LOCATION_IDS.get(name),
                    "name": name,
                    "pid": entity.pid,
                    "pillar": entity.pillar.value,
                },
                "jd_ref": {
                    "jd_id": f"JD-{suffix}",
                    "title": seat.job_description,
                    "hitl_gate_level": "L3",
                    "max_financial_spend": 0,
                },
                "assignment": {
                    "status": "vacant",
                    "confirmed_by_admin": False,
                    "assigned_at": None,
                    "candidate_proposed": None,
                },
                "profile_ref": {"profile_id": None},
                "model_ref": {
                    "model_id": "MODEL-UNASSIGNED",
                    "runtime_provider": "ollama_local",
                    "zero_cost_enforced": True,
                },
            }
            seats[SEATS_DIR / entity.pid / f"SEAT-{suffix}.yaml"] = record
    return seats
