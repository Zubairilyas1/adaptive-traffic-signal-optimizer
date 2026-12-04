"""Fuzz the NEMA dual ring with random preemption calls and releases (tracker C1, M6)."""

from __future__ import annotations

import random

import pytest

from src.decision.nema_dual_ring import NEMADualRingController, NEMAPhase, PhaseInterval

DT = 0.1
PARTNER = {1: 5, 2: 6, 3: 7, 4: 8, 5: 1, 6: 2, 7: 3, 8: 4}


def _greens(d) -> set[int]:
    return {i + 1 for i, ch in enumerate(d.signal_string_8) if ch == "G"}


def test_release_after_partial_preemption_resumes_cycling():
    """Agent repro: preempt phase 7 for 5.3 s from P1+P6 green, then release -> was all-red forever."""
    calls = {p: True for p in range(1, 9)}
    hw = {p: 1.0 for p in range(1, 9)}
    c = NEMADualRingController()
    c.ring1_phase = NEMAPhase.P1_SB_LEFT
    for _ in range(53):
        c.step(DT, calls, hw, 7)
    late_green = False
    for k in range(3000):  # 300 s after release
        d = c.step(DT, calls, hw, None)
        if k >= 1800:  # the last 120 s must still contain greens (old code locked all-red)
            late_green |= bool(_greens(d))
    assert late_green, "controller locked in all-red after preemption release"


@pytest.mark.parametrize("seed", range(40))
def test_random_preemptions_keep_safety_and_liveness(seed):
    rng = random.Random(seed)
    c = NEMADualRingController()
    t, last_green_t = 0.0, 0.0
    target = None
    for _ in range(int(900 / DT)):  # 15 simulated minutes
        if rng.random() < 0.004:  # toggle preemption at random moments, any target
            target = None if target is not None else rng.randint(1, 8)
        calls = {p: rng.random() < 0.7 for p in range(1, 9)}
        hw = {p: rng.uniform(0.5, 5.0) for p in range(1, 9)}
        d = c.step(DT, calls, hw, target)  # step() itself asserts no conflicting greens
        t += DT
        greens = _greens(d)
        if greens:
            last_green_t = t
        if target is not None:
            # M6: while preempting, only the emergency pair may be green (no barrier flash)
            assert greens <= {target, PARTNER[target]}, (seed, t, target, d.signal_string_8)
        else:
            # C1 liveness: never more than 60 s without any green in normal operation
            assert t - last_green_t < 60.0, (seed, t, d.signal_string_8)
