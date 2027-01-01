"""Find domains registered to look like one of ours (typosquats used for phishing).

Generating the candidates works offline. Checking which exist needs DNS.
Only domains listed in CRYPTEX_OWNED_DOMAINS may be checked.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

_NEIGHBOURS = {
    "a": "qs",
    "c": "xv",
    "d": "sf",
    "e": "wr3",
    "i": "uo1l",
    "l": "k1i",
    "m": "n",
    "n": "bm",
    "o": "ip0",
    "r": "et",
    "s": "ad5",
    "t": "ry",
    "y": "tu",
}
_SWAPS = (("m", "rn"), ("rn", "m"), ("w", "vv"), ("d", "cl"))
_SUFFIXES = ("com", "co", "net", "org", "io", "app", "uk", "co.uk")

Resolver = Callable[[str], bool]
logger = logging.getLogger(__name__)
_watch_task: asyncio.Task | None = None


def owned_domains() -> set[str]:
    raw = os.getenv("CRYPTEX_OWNED_DOMAINS", "")
    return {d.strip().lower() for d in raw.split(",") if d.strip()}


def variants(domain: str) -> list[str]:
    """Every near-copy of `domain` worth checking."""
    name, _, suffix = domain.lower().partition(".")
    if not name or not suffix:
        raise ValueError(f"not a domain: {domain!r}")
    names = set()
    for i, char in enumerate(name):
        names.add(name[:i] + name[i + 1 :])  # missing letter
        names.add(name[:i] + char + name[i:])  # doubled letter
        names.update(name[:i] + n + name[i + 1 :] for n in _NEIGHBOURS.get(char, ""))
        if i:
            names.add(name[: i - 1] + char + name[i - 1] + name[i + 1 :])  # swapped
            names.add(name[:i] + "-" + name[i:])
    for old, new in _SWAPS:
        if old in name:
            names.add(name.replace(old, new, 1))
    names.discard(name)
    found = {f"{n}.{suffix}" for n in names if n and not n.startswith("-") and not n.endswith("-")}
    found.update(f"{name}.{s}" for s in _SUFFIXES if s != suffix)
    return sorted(found)


def resolves(domain: str) -> bool:
    try:
        socket.getaddrinfo(domain, None)
    except (OSError, UnicodeError):
        return False
    return True


def scan(domain: str, resolver: Resolver = resolves) -> list[str]:
    """Lookalikes of an owned domain that currently resolve."""
    domain = domain.strip().lower()
    if domain not in owned_domains():
        raise PermissionError(f"{domain!r} is not listed in CRYPTEX_OWNED_DOMAINS")
    candidates = variants(domain)
    with ThreadPoolExecutor(max_workers=16) as pool:
        return [
            d for d, live in zip(candidates, pool.map(resolver, candidates), strict=True) if live
        ]


def new_since_last(domain: str, found: list[str], state: Path) -> list[str]:
    """Record this run and return the names not seen before."""
    try:
        seen = json.loads(state.read_text(encoding="utf-8"))
    except FileNotFoundError:
        seen = {}
    previous = set(seen.get(domain, []))
    seen[domain] = sorted(previous | set(found))
    state.parent.mkdir(parents=True, exist_ok=True)
    # Write beside the file and swap it in, so a crash cannot leave half a history.
    partial = state.with_suffix(".tmp")
    partial.write_text(json.dumps(seen, indent=2), encoding="utf-8")
    partial.replace(state)
    return sorted(set(found) - previous)


def _state_path() -> Path:
    return Path(os.getenv("CRYPTEX_LOOKALIKE_STATE", "data/cryptex/lookalikes.json"))


def check_once(resolver: Resolver = resolves) -> int:
    """Check every owned domain and record new lookalikes in The Observatory."""
    from src.observability.observatory import EventCategory, EventSeverity, observe

    total = 0
    for domain in sorted(owned_domains()):
        if not resolver(domain):
            logger.warning("lookalike check skipped, an owned domain does not resolve")
            continue
        for name in new_since_last(domain, scan(domain, resolver), _state_path()):
            observe(
                "cryptex.lookalike.found",
                target=name,
                category=EventCategory.SECURITY,
                severity=EventSeverity.WARNING,
                service="cryptex",
            )
            total += 1
    return total


async def _watch_loop(interval: float) -> None:
    while True:
        try:
            await asyncio.to_thread(check_once)
        except Exception:  # one bad run must not end the watch
            logger.exception("lookalike check failed")
        await asyncio.sleep(interval)


def start_watch(interval: float = 86400) -> bool:
    """Start the daily watch. Does nothing until CRYPTEX_OWNED_DOMAINS is set."""
    global _watch_task
    if not owned_domains():
        return False
    if _watch_task is None or _watch_task.done():
        _watch_task = asyncio.create_task(_watch_loop(interval))
    return True


def main(argv: list[str] | None = None) -> int:
    """Exit 0 when nothing is new, 1 when something is, 2 when the check could not run."""
    domains = (sys.argv[1:] if argv is None else argv) or sorted(owned_domains())
    if not domains:
        print("Set CRYPTEX_OWNED_DOMAINS to the domains you own.")
        return 2
    state = _state_path()
    status = 0
    for domain in domains:
        try:
            if not resolves(domain):
                print(f"{domain}: does not resolve, so DNS may be down; not checked")
                return 2
            fresh = new_since_last(domain.lower(), scan(domain), state)
        except (PermissionError, ValueError, OSError) as exc:
            print(f"{domain}: {exc}")
            return 2
        for name in fresh:
            print(f"NEW lookalike of {domain}: {name}")
        status = max(status, int(bool(fresh)))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
