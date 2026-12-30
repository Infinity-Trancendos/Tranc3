import math

import pytest

from src.federated import FederatedRound, RejectedUpdate, RoundPolicy, clip_l2
from src.federated.aggregate import trimmed_mean


def _round(updates, **policy):
    fed = FederatedRound(2, RoundPolicy(**policy))
    for name, delta in updates.items():
        fed.submit(name, delta)
    return fed.close()


HONEST = {"a": [0.1, 0.2], "b": [0.1, 0.2], "c": [0.1, 0.2], "d": [0.1, 0.2]}


@pytest.mark.parametrize("method", ["median", "trimmed_mean"])
def test_robust_methods_ignore_one_hostile_participant(method):
    result = _round({**HONEST, "evil": [1000.0, -1000.0]}, method=method)
    assert result.delta == pytest.approx([0.1, 0.2])


def test_clipping_bounds_an_oversized_update():
    assert math.hypot(*clip_l2([30.0, 40.0], 1.0)) == pytest.approx(1.0)


def test_weighted_mean_caps_a_claimed_sample_count():
    fed = FederatedRound(
        1, RoundPolicy(method="mean", weight_by_samples=True, max_samples=10, min_participants=2)
    )
    fed.submit("small", [0.0], samples=10)
    fed.submit("boaster", [1.0], samples=10**9)
    assert fed.close().delta == pytest.approx([0.5])


@pytest.mark.parametrize("delta, samples", [([1.0], 1), ([float("nan"), 0.0], 1), ([0.0, 0.0], 0)])
def test_bad_updates_are_rejected_and_recorded(delta, samples):
    fed = FederatedRound(2)
    with pytest.raises(RejectedUpdate):
        fed.submit("bad", delta, samples)
    for name, value in HONEST.items():
        fed.submit(name, value)
    assert [name for name, _ in fed.close().rejected] == ["bad"]


def test_one_participant_cannot_submit_twice():
    fed = FederatedRound(2)
    fed.submit("a", [0.0, 0.0])
    with pytest.raises(RejectedUpdate, match="already"):
        fed.submit("a", [1.0, 1.0])


def test_too_few_participants_leaves_the_round_open():
    fed = FederatedRound(2)
    fed.submit("a", [0.1, 0.2])
    with pytest.raises(RuntimeError, match="1 of 3"):
        fed.close()
    fed.submit("b", [0.1, 0.2])
    fed.submit("c", [0.1, 0.2])
    assert fed.close().participants == ("a", "b", "c")


@pytest.mark.parametrize(
    "policy",
    [
        {"method": "median", "noise_multiplier": 1.0},
        {"method": "mean", "weight_by_samples": True, "noise_multiplier": 1.0},
        {"method": "median", "weight_by_samples": True},
        {"method": "nonsense"},
        {"min_participants": 1},
    ],
)
def test_unsafe_policies_are_refused(policy):
    with pytest.raises(ValueError):
        RoundPolicy(**policy)


def test_noise_changes_the_result():
    assert _round(HONEST, method="mean", noise_multiplier=1.0).delta != [0.1, 0.2]


@pytest.mark.parametrize("field", ["max_norm", "noise_multiplier"])
@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_non_finite_limits_are_refused(field, value):
    with pytest.raises(ValueError):
        RoundPolicy(method="mean", **{field: value})


def test_a_two_participant_trimmed_mean_is_refused_up_front():
    with pytest.raises(ValueError):
        RoundPolicy(min_participants=2)


def test_a_large_trim_share_never_removes_every_update():
    assert trimmed_mean([[float(i)] for i in range(6)], [1.0] * 6, 0.4) == [2.5]
