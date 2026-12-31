"""The Town Hall's rules for work on the CranBania board.

Pure functions: cards in, findings out. The board records what people do; these
decide what the estate will not accept.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

EVIDENCE_PREFIX = "evidence:"
STALE_AFTER = timedelta(days=14)
MARK = "[town-hall]"

REOPEN = "reopen"  # move the card back to review
FLAG = "flag"  # record it on the card and in the report


@dataclass(frozen=True)
class Finding:
    card_id: str
    title: str
    rule: str
    action: str
    message: str


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def has_evidence(card: dict) -> bool:
    """A comment such as `Evidence: PR 1556, tests/test_x.py passes`."""
    for entry in card.get("journal", []):
        text = str(entry.get("message", "")).strip().lower()
        if text.startswith(EVIDENCE_PREFIX) and len(text) > len(EVIDENCE_PREFIX) + 5:
            return True
    return False


def inspect(card: dict, now: datetime | None = None) -> list[Finding]:
    now = now or datetime.now(timezone.utc)
    column = card.get("columnId")
    found: list[Finding] = []

    def add(rule: str, action: str, message: str) -> None:
        found.append(Finding(card["id"], card.get("title", ""), rule, action, message))

    if column == "done":
        if not has_evidence(card):
            add(
                "done-needs-evidence",
                REOPEN,
                "Marked done with no evidence. Add a comment starting 'Evidence:' that says "
                "what proves it, then move it to done again.",
            )
        return found

    if column in ("in_progress", "review") and not card.get("assignee"):
        add("work-needs-an-owner", FLAG, "Being worked on with nobody assigned to it.")
    due = card.get("slaDueAt")
    if due and not card.get("resolvedAt") and _time(due) < now:
        add("sla-breached", FLAG, f"SLA was due {due}.")
    updated = card.get("updatedAt")
    if column == "in_progress" and updated and now - _time(updated) > STALE_AFTER:
        add("stale", FLAG, f"In progress with no change for over {STALE_AFTER.days} days.")
    return found


def note_for(finding: Finding) -> str:
    return f"{MARK} {finding.rule}: {finding.message}"


def already_noted(card: dict, finding: Finding) -> bool:
    """A flag is written once, not on every pass."""
    start = f"{MARK} {finding.rule}:"
    return any(str(e.get("message", "")).startswith(start) for e in card.get("journal", []))
