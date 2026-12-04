"""Fail-safe handovers and watchdog freshness (tracker C3, H3)."""

from __future__ import annotations

import numpy as np

from src import config
from src.decision.actuator import AdaptiveActuator, SignalAspect
from src.decision.fail_safe import FailSafeSupervisor, FailureReason, HealthState, NEMAFailSafeWatchdog
from src.decision.intersection import load_intersection

INTER = load_intersection(config.ROOT / "configs" / "intersections" / "default.json")
RNG = np.random.default_rng(0)


def _frame():
    return RNG.integers(0, 255, (48, 64, 3), dtype=np.uint8)


def _assert_legal(states):
    """A green may only be followed by green of the SAME phase, or by yellow."""
    for a, b in zip(states, states[1:]):
        if a.active_aspect == SignalAspect.GREEN and b.active_aspect == SignalAspect.GREEN:
            assert a.active_phase_id == b.active_phase_id, (a.timestamp, a.active_phase_id, b.active_phase_id)
        if a.active_aspect == SignalAspect.YELLOW:
            assert b.active_aspect in (SignalAspect.YELLOW, SignalAspect.RED), b.timestamp


def _run(drop_from: float, drop_to: float, t_end: float = 200.0, dt: float = 0.5):
    wd = NEMAFailSafeWatchdog(timeout_s=2.0)
    sup = FailSafeSupervisor(AdaptiveActuator(INTER), wd, INTER)
    states, t = [], 0.0
    while t < t_end:
        if not (drop_from <= t < drop_to):
            wd.feed_heartbeat(t, frame=_frame())
        wd.evaluate(t)
        states.append(sup.step(t))
        t += dt
    return wd, states


def test_entering_and_leaving_failsafe_never_jumps_green_to_green():
    # camera lost while the adaptive controller is mid-cycle, recovered later
    for drop_from in (13.0, 31.5, 47.0, 66.0):
        _, states = _run(drop_from, drop_from + 40.0)
        _assert_legal(states)


def test_failsafe_continues_the_live_phase_instead_of_restarting_at_p1():
    wd, states = _run(50.0, 200.0)
    before = [s for s in states if s.timestamp < 52.0][-1]  # last adaptive state
    after = next(s for s in states if s.timestamp > 52.5)    # first fail-safe state
    if before.active_aspect == SignalAspect.GREEN:
        assert after.active_phase_id == before.active_phase_id


def test_second_failsafe_episode_does_not_reuse_a_stale_timer():
    """FS3: re-entering gave P1 0 s of green because the fallback timer was never reset."""
    _, states = _run(20.0, 40.0, t_end=300.0)
    _, states2 = _run(20.0, 40.0, t_end=300.0)
    assert [s.active_aspect for s in states] == [s.active_aspect for s in states2]  # deterministic
    wd = NEMAFailSafeWatchdog(timeout_s=2.0)
    sup = FailSafeSupervisor(AdaptiveActuator(INTER), wd, INTER)
    seq, t = [], 0.0
    while t < 400.0:
        lost = 20.0 <= t < 60.0 or 200.0 <= t < 260.0
        if not lost:
            wd.feed_heartbeat(t, frame=_frame())
        wd.evaluate(t)
        seq.append(sup.step(t))
        t += 0.5
    _assert_legal(seq)


def test_watchdog_does_not_recover_on_one_frame_followed_by_silence():
    """FS2: one healthy frame then nothing used to 'recover' after 3 s and flap."""
    wd = NEMAFailSafeWatchdog(timeout_s=2.0, recovery_window_s=3.0)
    wd.evaluate(5.0)  # no heartbeat ever -> fail-safe
    assert wd.state == HealthState.FAILSAFE_ACTIVE
    wd.feed_heartbeat(6.0, frame=_frame())
    for t in np.arange(6.5, 20.0, 0.5):
        wd.evaluate(float(t))
        assert wd.state == HealthState.FAILSAFE_ACTIVE, t


def test_frozen_identical_frames_trigger_failsafe():
    """FS1: the same frame repeated for 30 s stayed NORMAL."""
    wd = NEMAFailSafeWatchdog(timeout_s=2.0, frozen_after_s=3.0)
    f = _frame()
    for t in np.arange(0.0, 10.0, 0.5):
        wd.feed_heartbeat(float(t), frame=f)
        wd.evaluate(float(t))
    assert wd.state == HealthState.FAILSAFE_ACTIVE
    assert wd.last_failure_reason == FailureReason.FRAME_FROZEN
