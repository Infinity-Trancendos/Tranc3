#!/usr/bin/env python3
"""Put every open register item, and every failing service, on the Town Hall board.

Each item gets a permanent ID from its source file and wording, so running this
again adds only what is new. Nothing on the board is edited or deleted.

    CRANBANIA_URL=... CRANBANIA_API_KEY=... python scripts/townhall_import.py
    python scripts/townhall_import.py --dry-run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "workers" / "townhall-enforcer"))

import build_action_backlog as backlog  # noqa: E402
from board import Board  # noqa: E402

FLEET = ROOT / "docs" / "observatory" / "fleet-status.json"


def reference(prefix: str, *parts: str) -> str:
    return f"{prefix}-{hashlib.sha256('|'.join(parts).encode()).hexdigest()[:8]}"


def wanted_cards() -> list[dict]:
    cards: dict[str, dict] = {}
    locations = backlog._locations()
    for item in backlog.harvest():
        ref = reference("TSK", item["source"], item["action"])
        points, _ = backlog.size(item, locations)
        epic, _ = backlog.epic_for(item["source"])
        cards[ref] = {
            "title": f"{ref} {item['action']}"[:200],
            "description": (
                f"{item['action']}\n\n"
                f"Source: {item['source']}:{item['line']}\nRegister status: {item['status']}"
            ),
            "cardType": "task",
            "priority": "medium",
            "storyPoints": points,
            "prince2Stage": "initiation",
            "tags": [f"ref:{ref}", f"epic:{epic}", f"location:{item['location'] or 'unrouted'}"],
            "actor": "town-hall",
        }
    if FLEET.exists():
        for name, result in json.loads(FLEET.read_text())["services"].items():
            if result["status"] in ("healthy", "not checked"):
                continue
            ref = reference("ISS", name, result["status"])
            cards[ref] = {
                "title": f"{ref} {name}: {result['status']}",
                "description": result.get("detail", ""),
                "cardType": "incident",
                "priority": "high",
                "tags": [f"ref:{ref}", f"service:{name}"],
                "actor": "town-hall",
            }
    return list(cards.values())


def missing_from(board_cards: list[dict], wanted: list[dict]) -> list[dict]:
    have = {tag for card in board_cards for tag in card.get("tags", []) if tag.startswith("ref:")}
    return [card for card in wanted if card["tags"][0] not in have]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="count, write nothing")
    args = parser.parse_args(argv)
    wanted = wanted_cards()
    if args.dry_run:
        print(f"{len(wanted)} items would be on the board")
        return 0
    key = os.environ.get("CRANBANIA_API_KEY", "")
    if not key:
        parser.error("set CRANBANIA_API_KEY")
    board = Board(os.environ.get("CRANBANIA_URL", "http://localhost:8071"), key)
    new = missing_from(board.cards(), wanted)
    for card in new:
        board.create(card)
    print(f"added {len(new)}, already there {len(wanted) - len(new)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
