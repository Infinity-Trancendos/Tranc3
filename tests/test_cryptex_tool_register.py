from pathlib import Path

import yaml

REGISTER = Path(__file__).resolve().parents[1] / "config" / "cryptex" / "tool_register.yaml"
FREE_TO_USE_UNCHANGED = {"MIT", "Apache-2.0", "BSD-3-Clause"}


def _tools():
    return yaml.safe_load(REGISTER.read_text(encoding="utf-8"))["tools"]


def test_every_tool_has_a_licence_status_use_and_backup():
    for tool in _tools():
        assert {"name", "licence", "status", "use", "backup"} <= tool.keys(), tool
        assert tool["status"] in {"adopt", "backup", "optional", "lab-only", "rejected"}


def test_only_permissively_licensed_tools_are_adopted():
    for tool in _tools():
        if tool["status"] in {"adopt", "backup"}:
            assert tool["licence"] in FREE_TO_USE_UNCHANGED, tool["name"]
