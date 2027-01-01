"""One training round: accept updates, then combine them.

Offline by design: nothing here opens a socket or a file. Participants send the
change to the model they computed locally, never their training data.

What this does NOT give you:
- The coordinator sees each update. There is no secure aggregation.
- Noise is added, but no privacy budget is tracked, so no epsilon can be claimed.
- Participant identity is taken as given; authenticate before calling ``submit``.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Sequence

from src.federated.aggregate import METHODS, clip_l2


class RejectedUpdate(ValueError):
    """The update was not accepted into the round."""


@dataclass(frozen=True)
class RoundPolicy:
    method: str = "trimmed_mean"
    min_participants: int = 3
    max_norm: float = 1.0
    trim: float = 0.2
    weight_by_samples: bool = False
    #: Cap on a self-reported sample count, so nobody can claim all the weight.
    max_samples: int = 10_000
    #: Gaussian noise as a multiple of each participant's maximum influence.
    noise_multiplier: float = 0.0

    def __post_init__(self) -> None:
        if self.method not in METHODS:
            raise ValueError(f"unknown method {self.method!r}")
        if self.weight_by_samples and self.method != "mean":
            raise ValueError("only the mean can be weighted by sample count")
        if self.noise_multiplier and (self.method != "mean" or self.weight_by_samples):
            raise ValueError("noise needs the unweighted mean, where influence is bounded")
        if self.min_participants < 2 or self.max_norm <= 0 or not 0 <= self.trim < 0.5:
            raise ValueError("need min_participants >= 2, max_norm > 0 and 0 <= trim < 0.5")
        if self.noise_multiplier < 0 or self.max_samples < 1:
            raise ValueError("noise_multiplier and max_samples must not be negative or zero")
        if not math.isfinite(self.max_norm) or not math.isfinite(self.noise_multiplier):
            raise ValueError("max_norm and noise_multiplier must be finite")
        if self.method == "trimmed_mean" and self.trim and self.min_participants < 3:
            raise ValueError("a trimmed mean needs min_participants >= 3")


@dataclass(frozen=True)
class RoundResult:
    delta: list[float]
    participants: tuple[str, ...]
    rejected: tuple[tuple[str, str], ...]
    method: str


@dataclass
class FederatedRound:
    dimension: int
    policy: RoundPolicy = field(default_factory=RoundPolicy)
    _updates: dict[str, tuple[list[float], int]] = field(default_factory=dict)
    _rejected: list[tuple[str, str]] = field(default_factory=list)
    _closed: bool = False

    def submit(self, client_id: str, delta: Sequence[float], samples: int = 1) -> None:
        reason = None
        if self._closed:
            reason = "round is closed"
        elif client_id in self._updates:
            reason = "already submitted"
        elif len(delta) != self.dimension:
            reason = "wrong dimension"
        elif not all(math.isfinite(value) for value in delta):
            reason = "non-finite value"
        elif samples < 1:
            reason = "sample count below 1"
        if reason:
            self._rejected.append((client_id, reason))
            raise RejectedUpdate(f"{client_id}: {reason}")
        clipped = clip_l2(delta, self.policy.max_norm)
        self._updates[client_id] = (clipped, min(samples, self.policy.max_samples))

    def close(self) -> RoundResult:
        """Combine the updates. Fails, and stays open, if too few have arrived."""
        if self._closed:
            raise RuntimeError("round is already closed")
        count = len(self._updates)
        if count < self.policy.min_participants:
            raise RuntimeError(f"{count} of {self.policy.min_participants} participants")
        vectors = [vector for vector, _ in self._updates.values()]
        weights = [s if self.policy.weight_by_samples else 1 for _, s in self._updates.values()]
        delta = METHODS[self.policy.method](vectors, weights, self.policy.trim)
        if self.policy.noise_multiplier:
            rng = random.SystemRandom()
            sigma = self.policy.noise_multiplier * self.policy.max_norm / count
            delta = [value + rng.gauss(0.0, sigma) for value in delta]
        self._closed = True
        return RoundResult(delta, tuple(self._updates), tuple(self._rejected), self.policy.method)
