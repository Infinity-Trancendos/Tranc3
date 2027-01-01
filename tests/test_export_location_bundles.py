"""The exporter copies what it may and refuses what it must."""

import pytest
import yaml

from scripts import export_location_bundles as bundles
from src.entities.platform import PLATFORM_ENTITIES


@pytest.mark.parametrize("name", [".env", "a/.env.production", "server.pem", "deploy/id_rsa"])
def test_secret_files_are_refused(tmp_path, name):
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text("x")
    assert bundles.copy_file(tmp_path, name, tmp_path / "out") is None


def test_example_env_and_ordinary_code_are_copied(tmp_path):
    for name in (".env.example", ".env.production.example", "app.py"):
        (tmp_path / name).write_text("x")
        assert bundles.copy_file(tmp_path, name, tmp_path / "out" / name)


def test_symlink_and_private_key_body_are_refused(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (tmp_path / "outside").write_text("x")
    (repo / "link").symlink_to(tmp_path / "outside")
    (repo / "notes.txt").write_text("-----BEGIN RSA PRIVATE KEY-----")
    assert bundles.copy_file(repo, "link", tmp_path / "out") is None
    assert bundles.copy_file(repo, "notes.txt", tmp_path / "out") is None


def test_an_unreadable_file_is_refused_not_fatal(tmp_path, monkeypatch):
    (tmp_path / "app.py").write_text("x")

    def denied(_self):
        raise PermissionError("denied")

    monkeypatch.setattr(bundles.Path, "read_bytes", denied)
    assert bundles.copy_file(tmp_path, "app.py", tmp_path / "out") is None


def test_a_failed_git_call_exits_non_zero(tmp_path, monkeypatch):
    def broken():
        raise bundles.subprocess.CalledProcessError(128, "git")

    monkeypatch.setattr(bundles, "estate_files", broken)
    assert bundles.main(["--out", str(tmp_path / "out")]) == 1


@pytest.mark.parametrize("flags", [{"public": False}, {"first_party": False}])
def test_private_or_third_party_sources_yield_nothing(tmp_path, flags):
    spec = {"public": True, "first_party": True, "paths": {"": ["The Spark"]}, **flags}
    (tmp_path / "r" / ".git").mkdir(parents=True)
    assert list(bundles.source_files({"sources": {"r": spec}}, tmp_path)) == []


def test_configured_sources_only_name_real_locations():
    config = yaml.safe_load(bundles.CONFIG.read_text(encoding="utf-8"))
    for spec in config["sources"].values():
        for locations in spec["paths"].values():
            assert set(locations) <= set(PLATFORM_ENTITIES)


def test_an_out_path_that_is_a_file_is_refused_cleanly(tmp_path):
    (tmp_path / "out").write_text("x")
    with pytest.raises(SystemExit) as stop:
        bundles.main(["--out", str(tmp_path / "out")])
    assert stop.value.code == 2


def test_an_executable_stays_executable(tmp_path):
    source = tmp_path / "repo" / "deploy.sh"
    source.parent.mkdir()
    source.write_text("#!/bin/sh\n", encoding="utf-8")
    source.chmod(0o755)
    assert bundles.copy_file(source.parent, "deploy.sh", tmp_path / "out" / "deploy.sh")
    assert (tmp_path / "out" / "deploy.sh").stat().st_mode & 0o111
