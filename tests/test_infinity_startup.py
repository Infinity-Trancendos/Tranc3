"""Guards for the faults that stopped the Infinity services starting or working."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

INFINITY = (
    "infinity-auth",
    "infinity-portal-service",
    "infinity-one-service",
    "infinity-admin-service",
    "infinity-shards-service",
    "infinity-bridge-service",
    "users-service",
)


def test_publish_accepts_an_event_object():
    """Callers pass a SentinelEvent; refusing it crashed services at startup."""
    from Dimensionals.infinity.sentinel_station import SentinelEvent, SentinelStation

    event = SentinelEvent(channel="system", event_type="startup", source="test", payload={})
    asyncio.run(SentinelStation().publish(event))


@pytest.mark.parametrize("service", INFINITY)
def test_image_contains_dimensionals_when_the_code_imports_it(service):
    folder = ROOT / "workers" / service
    imports = any(
        re.search(r"^\s*(from|import) Dimensionals", path.read_text(), re.M)
        for path in folder.glob("*.py")
    )
    if imports:
        dockerfile = (folder / "Dockerfile").read_text()
        assert re.search(r"^COPY .*Dimensionals/", dockerfile, re.M)


@pytest.mark.parametrize("service", INFINITY)
def test_dockerfile_copies_exist_from_the_compose_build_context(service):
    """Compose builds these from the repository root, so COPY paths are root-relative."""
    dockerfile = (ROOT / "workers" / service / "Dockerfile").read_text()
    for line in re.findall(r"^COPY (.+)$", dockerfile, re.M):
        parts = [p for p in line.split() if not p.startswith("--")]
        if any(p.startswith("--from=") for p in line.split()):
            continue
        for source in parts[:-1]:
            assert source != ".", f"{service}: copies the whole repository"
            assert list(ROOT.glob(source.rstrip("/"))), f"{service}: {source} does not exist"


def test_auth_is_given_cors_origins_in_compose():
    compose = (ROOT / "docker-compose.production.yml").read_text()
    block = compose.split("\n  infinity-auth:\n", 1)[1].split("\n  infinity-", 1)[0]
    assert "CORS_ORIGINS=" in block


def test_the_driver_sqlalchemy_picks_for_postgresql_is_required():
    """SQLAlchemy 2.1 moved the postgresql:// default from psycopg2 to psycopg."""
    requirements = (ROOT / "requirements.txt").read_text()
    pinned = re.search(r"^sqlalchemy==(\d+)\.(\d+)", requirements, re.M)
    if pinned and (int(pinned[1]), int(pinned[2])) >= (2, 1):
        assert re.search(r"^psycopg(\[binary\])?==", requirements, re.M)


def test_the_redis_topic_uses_the_channel_value():
    """Enum members arrive here; other processes listen on the value, not the member name."""
    from Dimensionals.infinity.nomenclature import SentinelChannel
    from Dimensionals.infinity.sentinel_station import SentinelStation

    station = SentinelStation()
    member = next(iter(SentinelChannel))
    assert station._topic(member) == station._topic(member.value)
    assert station._topic(member).endswith(member.value)
