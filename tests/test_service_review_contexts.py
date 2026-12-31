"""A package copied from a named build context is in the image."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_service_review as review  # noqa: E402


def test_a_module_in_the_supplied_context_resolves():
    supplied = {"Dimensionals": review.ROOT / "Dimensionals"}
    assert review.resolves_from("Dimensionals.service_auth_fastapi", supplied)


def test_a_module_that_context_lacks_is_still_reported():
    supplied = {"Dimensionals": review.ROOT / "Dimensionals"}
    assert not review.resolves_from("Dimensionals.no_such_module", supplied)
    assert not review.resolves_from("src.observability", supplied)
