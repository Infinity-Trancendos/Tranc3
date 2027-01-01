#!/usr/bin/env python3
"""Write ``locations/<PID>/SEAT-*.yaml``; ``--check`` reports drift instead.

An existing file is never overwritten: once an admin fills a Seat, the file is
the record of that decision and the generator is not.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.seats.registry import build_seats  # noqa: E402


def write_seat(path: Path, seat: dict) -> None:
    """Write via a temporary file, so a failure cannot leave a partial Seat.

    A truncated file would be permanent: an existing Seat is never rewritten.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".partial")
    try:
        partial.write_text(yaml.safe_dump(seat, sort_keys=False), encoding="utf-8")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if a Seat file is missing")
    args = parser.parse_args(argv)

    try:
        missing = {path: seat for path, seat in build_seats().items() if not path.exists()}
    except OSError as exc:
        print(f"cannot inspect existing Seat files: {exc}", file=sys.stderr)
        return 1
    if args.check:
        for path in missing:
            print(f"missing: {path.relative_to(ROOT)}")
        return 1 if missing else 0

    for path, seat in missing.items():
        try:
            write_seat(path, seat)
        except OSError as exc:
            print(f"cannot write {path}: {exc}", file=sys.stderr)
            return 1
    print(f"wrote {len(missing)} Seat files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
