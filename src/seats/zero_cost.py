"""Refuse any model route that could cost money."""

from __future__ import annotations

from typing import Any, Mapping
from urllib.parse import urlsplit

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})

# TODO(owner): hosts on your own network that a Seat may call besides loopback,
# e.g. the compose service name "ollama". Empty means loopback only, so a
# containerised Ollama is refused until it is named here.
APPROVED_INTERNAL_HOSTS: frozenset[str] = frozenset()


class ZeroCostViolation(RuntimeError):
    """A model route that is metered, keyed or not on approved infrastructure."""


def enforce_zero_cost(model_config: Mapping[str, Any]) -> None:
    """Raise unless ``model_config`` is unmetered, keyless and local.

    The host is parsed rather than substring-matched: ``localhost.example.com``
    and ``http://localhost@example.com`` both contain "localhost".
    """
    if model_config.get("cost_per_token", 0) != 0:
        raise ZeroCostViolation("metered route: cost_per_token is not zero")
    if model_config.get("api_key") is not None:
        raise ZeroCostViolation("keyed route: an API key implies an account that can bill")
    parts = urlsplit(str(model_config.get("endpoint", "")))
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ZeroCostViolation("endpoint is not an http(s) URL with a host")
    if parts.hostname not in LOOPBACK_HOSTS | APPROVED_INTERNAL_HOSTS:
        raise ZeroCostViolation(f"unapproved host: {parts.hostname}")
