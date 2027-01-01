import json
import socket
from concurrent.futures import ThreadPoolExecutor

import pytest

from src.cryptex import lookalike


def test_variants_cover_the_usual_tricks():
    found = lookalike.variants("example.com")
    for name in ("exmple.com", "exampple.com", "examlpe.com", "exarnple.com", "example.co"):
        assert name in found
    assert "example.com" not in found


def test_only_owned_domains_are_checked(monkeypatch):
    monkeypatch.setenv("CRYPTEX_OWNED_DOMAINS", "example.com")
    with pytest.raises(PermissionError):
        lookalike.scan("someone-else.com", resolver=lambda _: True)


def test_scan_returns_only_live_names_and_reports_each_once(monkeypatch, tmp_path):
    monkeypatch.setenv("CRYPTEX_OWNED_DOMAINS", "example.com")
    found = lookalike.scan("example.com", resolver=lambda d: d == "exmple.com")
    assert found == ["exmple.com"]
    state = tmp_path / "seen.json"
    assert lookalike.new_since_last("example.com", found, state) == ["exmple.com"]
    assert lookalike.new_since_last("example.com", found, state) == []


def test_watch_records_each_new_name_once(monkeypatch, tmp_path):
    monkeypatch.setenv("CRYPTEX_OWNED_DOMAINS", "example.com")
    monkeypatch.setenv("CRYPTEX_LOOKALIKE_STATE", str(tmp_path / "seen.json"))

    def live(name):
        return name in {"example.com", "exmple.com"}

    assert lookalike.check_once(live) == 1
    assert lookalike.check_once(live) == 0


def test_watch_stays_off_until_domains_are_set(monkeypatch):
    monkeypatch.delenv("CRYPTEX_OWNED_DOMAINS", raising=False)
    assert lookalike.start_watch() is False


def test_nothing_owned_is_not_a_clean_result(monkeypatch):
    monkeypatch.delenv("CRYPTEX_OWNED_DOMAINS", raising=False)
    assert lookalike.main([]) == 2


def test_a_failed_write_keeps_the_old_history(monkeypatch, tmp_path):
    state = tmp_path / "seen.json"
    lookalike.new_since_last("example.com", ["exmple.com"], state)
    before = state.read_text()

    def fail(*_):
        raise OSError("disk full")

    monkeypatch.setattr(lookalike.Path, "replace", fail)
    with pytest.raises(OSError):
        lookalike.new_since_last("example.com", ["examp1e.com"], state)
    assert state.read_text() == before


@pytest.mark.parametrize("code", [socket.EAI_AGAIN, socket.EAI_FAIL])
def test_a_failed_lookup_is_not_reported_as_clean(monkeypatch, code):
    def broken(*_):
        raise socket.gaierror(code, "dns trouble")

    monkeypatch.setattr(lookalike.socket, "getaddrinfo", broken)
    monkeypatch.setenv("CRYPTEX_OWNED_DOMAINS", "example.com")
    with pytest.raises(OSError):
        lookalike.scan("example.com")
    assert lookalike.main(["example.com"]) == 2


def test_parallel_writers_lose_nothing(tmp_path):
    state = tmp_path / "seen.json"
    names = [f"name{i}.com" for i in range(40)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        fresh = list(pool.map(lambda n: lookalike.new_since_last("d.com", [n], state), names))
    assert sorted(x for batch in fresh for x in batch) == sorted(names)
    assert json.loads(state.read_text())["d.com"] == sorted(names)
    assert not list(tmp_path.glob("*.tmp"))


def test_a_write_that_fails_partway_leaves_nothing_behind(monkeypatch, tmp_path):
    def fail(*_, **__):
        raise OSError("disk full")

    monkeypatch.setattr(lookalike.json, "dump", fail)
    with pytest.raises(OSError):
        lookalike.new_since_last("example.com", ["exmple.com"], tmp_path / "seen.json")
    assert not list(tmp_path.glob("*.tmp"))
