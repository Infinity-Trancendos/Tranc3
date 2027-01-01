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

# Found 2027-01-01 and not yet fixed. Remove entries as they are fixed; never add one.
KNOWN = {
    ("Dimensionals/architecture/oci_adaptive_provider.py", "MINIO_ACCESS_KEY"),
    ("Dimensionals/architecture/oci_adaptive_provider.py", "MINIO_SECRET_KEY"),
    ("Dimensionals/architecture/smart_storage.py", "MINIO_ACCESS_KEY"),
    ("Dimensionals/architecture/smart_storage.py", "MINIO_SECRET_KEY"),
    ("deploy/cuckoo/init.py", "ICEBOX_SECRET"),
    ("src/registry/file_registry.py", "REGISTRY_SIGNING_KEY"),
    ("src/security/ip_protection.py", "IP_PROTECTION_KEY"),
    ("workers/analytics-service/worker.py", "MINIO_ROOT_PASSWORD"),
    ("workers/storage-service/config.py", "MINIO_ROOT_PASSWORD"),
    ("workers/storage-service/worker.py", "MINIO_ROOT_PASSWORD"),
}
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


def test_no_new_written_in_secret_defaults():
    assert _found() - KNOWN - PUBLIC == set()


def test_fixed_defaults_are_removed_from_the_known_list():
    assert KNOWN - _found() == set()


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
