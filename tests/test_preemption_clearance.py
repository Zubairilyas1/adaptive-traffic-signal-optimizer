"""Preemption must never cut a change interval short (tracker C2, H1)."""

from __future__ import annotations

import logging

import pytest

from src.analysis.preemption import PreemptionRequest
from src.decision.clearance import DEFAULT_ALL_RED_S, DEFAULT_YELLOW_S
from src.rl.live_policy import LivePolicyActuator, LiveSignalAspect

logging.disable(logging.WARNING)
Q = {"N": 5, "S": 5, "E": 5, "W": 5}
G, Y, R = LiveSignalAspect.GREEN, LiveSignalAspect.YELLOW, LiveSignalAspect.ALL_RED


def _req(approach: str) -> PreemptionRequest:
    return PreemptionRequest(1, "ambulance", approach, 40, 30, 3, 0)


def _runs(seq):
    """Compress [(phase, aspect)] into [[(phase, aspect), duration_ticks], ...]."""
    out = []
    for x in seq:
        if out and out[-1][0] == x:
            out[-1][1] += 1
        else:
            out.append([x, 1])
    return out


@pytest.mark.parametrize("approach", ["N", "E"])
@pytest.mark.parametrize("trigger_tick", range(0, 40))
def test_no_illegal_transition_whenever_preemption_starts(approach, trigger_tick):
    """From any moment of a fixed cycle, a preemption may only produce legal sequences:
    yellow is never followed directly by green, all-red never by yellow, and green never
    jumps to a different phase without yellow + all-red."""
    dt = 1.0
    a = LivePolicyActuator("fixed", fixed_green=10)
    seq = []
    for i in range(80):
        if i == trigger_tick:
            a.request_preemption(_req(approach))
        d = a.step(Q, dt)
        seq.append((d.active_phase, d.active_aspect))
    for (p0, a0), (p1, a1) in zip(seq, seq[1:]):
        if a0 == Y:
            assert a1 in (Y, R), seq          # C2: yellow -> green snap-back
        if a0 == R:
            assert a1 in (R, G), seq          # red -> yellow -> red
        if a0 == G and a1 == G:
            assert p0 == p1, seq              # green -> different green with no clearance


@pytest.mark.parametrize("dt", [1.0, 0.5, 0.1])
def test_preemption_shows_full_ite_yellow_and_all_red(dt):
    """H1: was 3.0 s of a 3.28 s yellow (timer compared after incrementing)."""
    a = LivePolicyActuator("fixed", fixed_green=1000)
    a.step(Q, dt)
    a.request_preemption(_req("E"))
    seq = [a.step(Q, dt).active_aspect for _ in range(int(20 / dt))]
    runs = _runs(seq)
    yellow = next(n for x, n in runs if x == Y) * dt
    all_red = next(n for x, n in runs if x == R) * dt
    assert yellow >= DEFAULT_YELLOW_S - 1e-9
    assert all_red >= DEFAULT_ALL_RED_S - 1e-9
