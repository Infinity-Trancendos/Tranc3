"""The fleet check must not report a service as fine when it is not."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import fleet_check  # noqa: E402


def test_the_env_file_cannot_move_the_port_traffic_is_sent_to():
    spec = {"environment": ["PORT=8006"], "env_file": [".env.production"]}
    assert fleet_check._port(spec, []) == (8006, True)


def test_a_traefik_label_wins_over_the_dockerfile():
    spec = {"labels": ["traefik.http.services.x.loadbalancer.server.port=8044"]}
    assert fleet_check._port(spec, [("EXPOSE", "9999")]) == (8044, True)


def test_templates_do_not_put_every_service_on_one_port():
    for name in (".env.production.example", ".env.example"):
        lines = (fleet_check.ROOT / name).read_text().splitlines()
        assert not any(line.startswith("PORT=") for line in lines), name


def test_copy_of_a_path_that_does_not_exist_is_reported(tmp_path):
    missing, _ = fleet_check._stage([("COPY", "absent.py .")], tmp_path, {}, tmp_path / "app")
    assert missing == ["absent.py"]
