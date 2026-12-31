"""Work cannot be closed on the Town Hall board without saying what proves it."""

from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workers" / "townhall-enforcer"))
sys.path.insert(0, str(ROOT / "scripts"))

import rules  # noqa: E402
import townhall_import  # noqa: E402

NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)


def card(**fields):
    return {"id": "c1", "title": "t", "columnId": "backlog", "journal": [], **fields}


def names(found):
    return {f.rule for f in found}


def test_done_without_evidence_is_reopened():
    (finding,) = rules.inspect(card(columnId="done"), NOW)
    assert finding.action == rules.REOPEN


def test_done_with_evidence_stands():
    proven = card(columnId="done", journal=[{"message": "Evidence: tests/test_x.py passes"}])
    assert rules.inspect(proven, NOW) == []


def test_an_empty_evidence_comment_does_not_count():
    empty = card(columnId="done", journal=[{"message": "Evidence: "}])
    assert names(rules.inspect(empty, NOW)) == {"done-needs-evidence"}


def test_unowned_overdue_stale_work_is_flagged():
    late = card(
        columnId="in_progress",
        slaDueAt="2026-12-01T00:00:00.000Z",
        updatedAt="2026-12-01T00:00:00.000Z",
    )
    assert names(rules.inspect(late, NOW)) == {"work-needs-an-owner", "sla-breached", "stale"}


def test_a_flag_is_written_once():
    (finding,) = rules.inspect(card(columnId="review"), NOW)
    noted = card(columnId="review", journal=[{"message": rules.note_for(finding)}])
    assert rules.already_noted(noted, finding)


def test_importing_twice_adds_nothing():
    wanted = townhall_import.wanted_cards()
    assert wanted
    assert townhall_import.missing_from(wanted, wanted) == []


def test_ids_do_not_depend_on_line_numbers():
    assert townhall_import.reference("TSK", "a.md", "do it") == townhall_import.reference(
        "TSK", "a.md", "do it"
    )


def test_an_unwritable_log_is_reported_and_does_not_raise(tmp_path):
    # Many services have a worker.py, so load this one by path under its own name.
    spec = importlib.util.spec_from_file_location(
        "townhall_enforcer_worker", ROOT / "workers" / "townhall-enforcer" / "worker.py"
    )
    worker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)

    class EmptyBoard:
        def cards(self):
            return []

    blocker = tmp_path / "a-file"
    blocker.write_text("x")
    worker.run_pass(EmptyBoard(), blocker / "enforcement.jsonl")

    assert worker._last["ok"] is False
    assert "enforcement log" in worker._last["error"]


def test_the_whole_instruction_reaches_the_card():
    harvested = townhall_import.backlog.harvest()
    longest = max(harvested, key=lambda item: len(item["action"]))
    ref = townhall_import.reference("TSK", longest["source"], longest["action"])
    card = next(c for c in townhall_import.wanted_cards() if c["tags"][0] == f"ref:{ref}")
    assert longest["action"] in card["description"]


def test_one_refused_card_does_not_stop_the_others(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "townhall_enforcer_worker_2", ROOT / "workers" / "townhall-enforcer" / "worker.py"
    )
    worker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)
    moved = []

    class HalfBrokenBoard:
        def cards(self):
            return [card(id="bad", columnId="done"), card(id="good", columnId="done")]

        def comment(self, card_id, message):
            if card_id == "bad":
                raise OSError("refused")

        def move(self, card_id, column):
            moved.append((card_id, column))

    worker.run_pass(HalfBrokenBoard(), tmp_path / "log.jsonl")

    assert moved == [("good", "review")]
    assert worker._last["ok"] is False
    assert "card bad" in worker._last["error"]
