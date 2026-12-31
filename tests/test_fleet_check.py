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


def test_a_real_env_file_is_never_copied_into_a_service_under_test(tmp_path):
    context = tmp_path / "ctx"
    (context / "nested").mkdir(parents=True)
    for name in (".env", ".env.production", "nested/.env", "app.py"):
        (context / name).write_text("x")

    fleet_check._stage([("COPY", ". .")], context, {}, tmp_path / "app")

    copied = {p.relative_to(tmp_path / "app").as_posix() for p in (tmp_path / "app").rglob("*")}
    assert copied == {"app.py", "nested"}


def test_every_port_a_service_opens_is_reserved(tmp_path):
    (tmp_path / ".bin").mkdir()
    (tmp_path / ".bin" / "start.sh").write_text("uvicorn a --port 8000 & uvicorn b --port 8001")
    assert fleet_check._ports_used("start.sh", tmp_path, 8000, []) == [8000, 8001]
