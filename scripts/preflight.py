#!/usr/bin/env python3
"""Run every single-line `python scripts/...` check from ci.yml on this machine."""

import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CI = ROOT / ".github" / "workflows" / "ci.yml"


def ci_checks(text: str) -> list[list[str]]:
    lines = re.findall(r"^\s*run:\s*python3? (scripts/\S+\.py[^\n|&;]*)$", text, re.MULTILINE)
    return [shlex.split(line) for line in lines]


def main() -> int:
    try:
        checks = ci_checks(CI.read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"preflight: cannot read {CI}: {exc}")
        return 2
    if not checks:
        print("preflight: found no checks, so nothing was verified")
        return 2
    failed = []
    for check in checks:
        name = " ".join(check)
        try:
            done = subprocess.run(
                [sys.executable, *check], cwd=ROOT, capture_output=True, text=True, timeout=600
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            failed.append(name)
            print(f"FAIL {name}\n{exc}")
            continue
        if done.returncode:
            failed.append(name)
            print(f"FAIL {name}\n{(done.stdout + done.stderr)[-1500:]}")
    print(f"preflight: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
