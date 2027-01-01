"""Fail-closed guards: nothing may quietly fall back to something weaker."""

import base64
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
AUTH_DIR = ROOT / "workers" / "infinity-auth"

# A secret, password or key read with a non-empty written-in default.
_DEFAULT = re.compile(
    r"""(?:getenv|environ\.get)\(\s*["']([A-Z0-9_]*(?:SECRET|PASSWORD|_KEY))["']\s*,"""
    r"""\s*(?:os\.getenv\(\s*["'][A-Z0-9_]+["']\s*,\s*)?["'][^"']+["']"""
)

# Not a secret: "textbelt" is the provider's published free-tier key.
PUBLIC = {("workers/sms-service/worker.py", "TEXTBELT_KEY")}


def _found() -> set[tuple[str, str]]:
    listed = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    hits = set()
    for name in listed:
        if name.startswith(("tests/", "archive/")):
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            continue
        hits.update((name, match.group(1)) for match in _DEFAULT.finditer(text))
    return hits


def test_no_written_in_secret_defaults():
    assert _found() - PUBLIC == set()


def test_signing_refuses_to_run_without_a_key(monkeypatch):
    from src.registry.file_registry import registry
    from src.security.ip_protection import fingerprint_request

    for name in ("REGISTRY_SIGNING_KEY", "IP_PROTECTION_KEY", "SECRET_KEY"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(RuntimeError, match="REGISTRY_SIGNING_KEY"):
        registry.sign("0" * 64, "fid", "1")
    with pytest.raises(RuntimeError, match="IP_PROTECTION_KEY"):
        fingerprint_request("127.0.0.1", "agent", "user")


@pytest.mark.parametrize("password", ["", "minioadmin"])
def test_storage_service_will_not_start_on_a_default_password(monkeypatch, password):
    monkeypatch.setenv("STORAGE_MINIO", "1")
    monkeypatch.setenv("MINIO_ROOT_USER", "someone")
    monkeypatch.setenv("MINIO_ROOT_PASSWORD", password)
    path = ROOT / "workers" / "storage-service" / "config.py"
    spec = importlib.util.spec_from_file_location("storage_config_under_test", path)
    with pytest.raises(RuntimeError, match="MINIO_ROOT_PASSWORD"):
        spec.loader.exec_module(importlib.util.module_from_spec(spec))


@pytest.fixture
def auth_service(monkeypatch):
    monkeypatch.syspath_prepend(str(AUTH_DIR))
    monkeypatch.delitem(sys.modules, "config", raising=False)
    spec = importlib.util.spec_from_file_location("infinity_auth_service", AUTH_DIR / "service.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop("config", None)


def _unsigned_token() -> str:
    def part(data):
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    return f"{part({'alg': 'none'})}.{part({'sub': 'intruder', 'exp': 9999999999})}."


def test_forged_unsigned_tokens_are_refused(auth_service):
    forged = _unsigned_token()
    plain = base64.b64encode(json.dumps({"sub": "intruder"}).encode()).decode()
    assert auth_service.decode_access_token(forged) is None
    assert auth_service.decode_access_token(plain) is None


def test_missing_jwt_library_is_an_error_not_a_downgrade(auth_service):
    with patch.dict(sys.modules, {"jwt": None}), pytest.raises(ImportError):
        auth_service.decode_access_token(_unsigned_token())
