"""Town Hall enforcer — applies the work rules to the board on a timer.

Internal only. Serves /health and /report; every pass is appended to
enforcement.jsonl so there is a record of what was enforced and when.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from board import Board
from rules import REOPEN, already_noted, inspect, note_for

logger = logging.getLogger("townhall-enforcer")

_last: dict = {"ran_at": None, "ok": False, "error": "no pass yet", "findings": []}


def enforce(board: Board) -> list[dict]:
    """One pass over every card. Returns what was found and done."""
    done: list[dict] = []
    for card in board.cards():
        for finding in inspect(card):
            noted = already_noted(card, finding)
            if finding.action == REOPEN:
                board.move(finding.card_id, "review")
                board.comment(finding.card_id, note_for(finding))
            elif not noted:
                board.comment(finding.card_id, note_for(finding))
            done.append(
                {
                    "card": finding.card_id,
                    "title": finding.title,
                    "rule": finding.rule,
                    "action": finding.action,
                }
            )
    return done


def run_pass(board: Board, log_path: Path) -> None:
    global _last
    stamp = datetime.now(timezone.utc).isoformat()
    try:
        findings = enforce(board)
        _last = {"ran_at": stamp, "ok": True, "error": "", "findings": findings}
    except Exception as error:  # the next pass must still happen
        logger.warning("pass failed: %s", error)
        _last = {"ran_at": stamp, "ok": False, "error": str(error)[:300], "findings": []}
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a") as log:
            log.write(json.dumps(_last) + "\n")
    except OSError as error:  # a full disk must not end the enforcement thread
        logger.error("cannot write %s: %s", log_path, error)
        _last = {**_last, "ok": False, "error": f"cannot write the enforcement log: {error}"[:300]}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - name fixed by the base class
        if self.path == "/health":
            # Healthy means the process serves; whether it can see the board is stated, not hidden.
            body = {
                "status": "healthy",
                "service": "townhall-enforcer",
                "last_pass_ok": _last["ok"],
                "last_pass": _last["ran_at"],
            }
        elif self.path == "/report":
            body = _last
        else:
            self.send_error(404)
            return
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt: str, *args) -> None:
        logger.debug(fmt, *args)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    key = os.environ.get("CRANBANIA_API_KEY", "")
    if not key:
        raise RuntimeError("CRANBANIA_API_KEY is required")
    board = Board(os.environ.get("CRANBANIA_URL", "http://cranbania:8071"), key)
    every = max(60, int(os.environ.get("ENFORCE_INTERVAL_SECONDS", "900")))
    log_path = Path(os.environ.get("ENFORCEMENT_LOG", "/data/enforcement.jsonl"))

    def loop() -> None:
        while True:
            run_pass(board, log_path)
            time.sleep(every if _last["ok"] else 30)

    threading.Thread(target=loop, daemon=True).start()
    port = int(os.environ.get("PORT", "8112"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()  # nosec B104 - container


if __name__ == "__main__":
    main()
