"""Seats match the schema, start vacant, and cannot route anywhere that bills."""

import jsonschema
import pytest
import yaml

from scripts import generate_seats
from src.entities.platform import PLATFORM_ENTITIES
from src.seats import registry
from src.seats.registry import SEATS_DIR, build_seats, load_schema
from src.seats.zero_cost import ZeroCostViolation, enforce_zero_cost

SEAT_FILES = sorted(SEATS_DIR.glob("*/SEAT-*.yaml"))


def _load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_every_location_has_a_seat_file():
    assert {path.parent.name for path in SEAT_FILES} == {e.pid for e in PLATFORM_ENTITIES.values()}
    assert not [path for path in build_seats() if not path.exists()]


@pytest.mark.parametrize("path", SEAT_FILES, ids=lambda p: p.stem)
def test_seat_file_matches_the_schema(path):
    jsonschema.validate(_load(path), load_schema())


def test_an_occupied_seat_was_confirmed_by_an_admin():
    for path in SEAT_FILES:
        assignment = _load(path)["assignment"]
        assert assignment["status"] == "vacant" or assignment["confirmed_by_admin"], path.name


@pytest.mark.parametrize(
    "endpoint",
    ["http://localhost:11434/api", "http://127.0.0.1:11434", "http://[::1]:11434"],
)
def test_loopback_is_allowed(endpoint):
    enforce_zero_cost({"endpoint": endpoint})


@pytest.mark.parametrize(
    "config",
    [
        {"endpoint": "http://localhost.example.com/v1"},
        {"endpoint": "http://localhost@example.com/v1"},
        {"endpoint": "https://api.example.com/?via=127.0.0.1"},
        {"endpoint": "file://localhost/etc/passwd"},
        {"endpoint": ""},
        {"endpoint": "http://localhost:11434", "api_key": "k"},
        {"endpoint": "http://localhost:11434", "cost_per_token": 0.000001},
    ],
)
def test_billable_or_unapproved_routes_are_refused(config):
    with pytest.raises(ZeroCostViolation):
        enforce_zero_cost(config)


def test_a_failed_write_leaves_no_partial_seat(tmp_path, monkeypatch):
    def full_disk(_self, _target):
        raise OSError("no space left on device")

    monkeypatch.setattr(generate_seats.Path, "replace", full_disk)
    with pytest.raises(OSError):
        generate_seats.write_seat(tmp_path / "SEAT-X-001.yaml", {"a": 1})
    assert list(tmp_path.iterdir()) == []


def test_an_unreadable_schema_names_the_file(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "SCHEMA_PATH", tmp_path / "missing.json")
    with pytest.raises(RuntimeError, match="missing.json"):
        load_schema()


def test_an_uninspectable_seat_directory_exits_non_zero(monkeypatch):
    def denied(_self):
        raise PermissionError("denied")

    monkeypatch.setattr(generate_seats.Path, "exists", denied)
    assert generate_seats.main(["--check"]) == 1
