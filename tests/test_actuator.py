"""Unit tests for the closed-loop real-time adaptive signal actuator."""

from __future__ import annotations

import pytest

from src import config
from src.analysis.kinematics import IntersectionSnapshot, LaneQueueSnapshot
from src.decision.actuator import (
    AdaptiveActuator,
    DecisionReason,
    SignalAspect,
)
from src.decision.intersection import load_intersection


@pytest.fixture
def test_intersection():
    path = config.ROOT / "configs" / "intersections" / "default.json"
    return load_intersection(path)


def test_actuator_enforces_min_green(test_intersection):
    actuator = AdaptiveActuator(test_intersection, min_green=7.0, max_green=30.0)

    # Initial state at t=0
    state = actuator.step(timestamp=0.0)
    assert state.active_aspect == SignalAspect.GREEN
    assert state.active_reason == DecisionReason.MIN_GREEN

    # At t=4.0s (less than 7.0s min_green), even if conflicting queue is high
    dummy_snap = IntersectionSnapshot(
        timestamp=4.0,
        approach_halted_pcu={"A": 0.0, "B": 15.0},
    )
    state = actuator.step(timestamp=4.0, snapshot=dummy_snap)
    assert state.active_aspect == SignalAspect.GREEN
    assert state.active_reason == DecisionReason.MIN_GREEN


def test_actuator_rest_in_green_when_no_conflicting_demand(test_intersection):
    actuator = AdaptiveActuator(test_intersection, min_green=7.0)

    # Advance past min_green to t=10.0s with zero conflicting queue
    dummy_snap = IntersectionSnapshot(
        timestamp=10.0,
        approach_halted_pcu={"A": 1.0, "B": 0.0},  # B has zero waiting cars!
    )
    state = actuator.step(timestamp=10.0, snapshot=dummy_snap)

    assert state.active_aspect == SignalAspect.GREEN
    assert state.active_reason == DecisionReason.REST_IN_GREEN


def test_actuator_triggers_gap_out_and_clearance(test_intersection):
    actuator = AdaptiveActuator(
        test_intersection,
        min_green=7.0,
        yellow_time=3.0,
        all_red_time=1.0,
        gap_threshold_s=3.0,
    )

    # 1. Step up to t=7.0s (min_green reached)
    actuator.step(0.0)
    actuator.step(7.0)

    # 2. At t=11.0s (gap is 11.0 - 0.0 = 11.0s > 3.0s), and approach B has 8.0 PCU waiting!
    dummy_snap = IntersectionSnapshot(
        timestamp=11.0,
        approach_halted_pcu={"A": 0.0, "B": 8.0},
    )
    state = actuator.step(timestamp=11.0, snapshot=dummy_snap)

    # Should trigger GAP-OUT and transition to YELLOW!
    assert state.active_aspect == SignalAspect.YELLOW
    assert len(actuator.events_log) >= 1
    assert actuator.events_log[-1].reason == DecisionReason.GAP_OUT

    # 3. Advance through yellow clearance (3.0s elapsed -> t=14.1s)
    state_yellow = actuator.step(timestamp=14.1, snapshot=dummy_snap)
    assert state_yellow.active_aspect == SignalAspect.RED  # Enters ALL-RED

    # 4. Advance through all-red clearance (1.0s elapsed -> t=15.2s)
    state_next = actuator.step(timestamp=15.2, snapshot=dummy_snap)
    assert state_next.active_aspect == SignalAspect.GREEN
    assert state_next.active_phase_id == "P2"  # Phase P2 (Approach B) is now GREEN!


def test_actuator_triggers_max_out(test_intersection):
    actuator = AdaptiveActuator(
        test_intersection,
        min_green=7.0,
        max_green=20.0,
        gap_threshold_s=100.0,  # Prevent gap-out
    )

    # Traffic flowing continuously on Phase 1 up to t=20.0s (max_green)
    # But Phase 2 has 10 PCU waiting!
    for t in range(0, 20):
        dummy_snap = IntersectionSnapshot(
            timestamp=float(t),
            approach_halted_pcu={"A": 0.0, "B": 10.0},
        )
        actuator.step(float(t), snapshot=dummy_snap)

    # At t=20.0s, max-out MUST trigger
    dummy_snap_20 = IntersectionSnapshot(
        timestamp=20.0,
        approach_halted_pcu={"A": 0.0, "B": 10.0},
    )
    state_20 = actuator.step(20.0, snapshot=dummy_snap_20)
    assert state_20.active_aspect == SignalAspect.YELLOW
    assert actuator.events_log[-1].reason == DecisionReason.MAX_OUT


def test_actuator_dilemma_zone_protection(test_intersection):
    actuator = AdaptiveActuator(
        test_intersection,
        min_green=7.0,
        max_green=30.0,
        gap_threshold_s=3.0,
    )

    # Advance past min_green to t=8.0s
    actuator.step(0.0)
    actuator.step(7.0)

    # A car is approaching at 45 km/h on Approach A within 1.0s headway!
    lane_snap = LaneQueueSnapshot(
        lane_id="A1",
        approach="A",
        flowing_count=1,
        avg_speed_km_h=45.0,
    )
    dummy_snap = IntersectionSnapshot(
        timestamp=8.0,
        lane_snapshots={"A1": lane_snap},
        approach_halted_pcu={"A": 0.0, "B": 10.0},
    )

    state = actuator.step(8.0, snapshot=dummy_snap)
    # Dilemma zone should HOLD green, not trigger gap-out!
    assert state.active_aspect == SignalAspect.GREEN
    assert state.active_reason == DecisionReason.DILEMMA_ZONE


def test_dilemma_zone_extension_cannot_exceed_max_green(test_intersection):
    """Regression: continuous fast arrivals must not hold green past max_green
    while a conflicting queue is waiting (previously green was held 299 s)."""
    actuator = AdaptiveActuator(test_intersection, min_green=7.0, max_green=30.0)
    active_app = actuator._get_approach_for_phase(actuator.active_phase_id)
    other_app = next(
        actuator._get_approach_for_phase(p)
        for p in actuator.phases
        if actuator._get_approach_for_phase(p) != active_app
    )

    for t in range(0, 120):
        snap = IntersectionSnapshot(
            timestamp=float(t),
            lane_snapshots={
                "L1": LaneQueueSnapshot("L1", active_app, flowing_count=1, avg_speed_km_h=50.0)
            },
            approach_halted_pcu={active_app: 0.0, other_app: 10.0},
        )
        actuator.step(float(t), snap)
        if actuator.current_aspect != SignalAspect.GREEN:
            break

    max_outs = [e for e in actuator.events_log if e.reason == DecisionReason.MAX_OUT]
    assert max_outs, "controller never maxed out under continuous dilemma-zone demand"
    assert max_outs[0].timestamp == pytest.approx(30.0)


def test_max_timer_starts_at_the_first_conflicting_call(test_intersection):
    """M11: max green is measured from the first conflicting call (NEMA), so after a long
    rest-in-green a waiting vehicle is served within max_green, and is never served sooner
    than the minimum while the active approach keeps flowing."""
    actuator = AdaptiveActuator(test_intersection, min_green=7.0, max_green=30.0)
    active_app = actuator._get_approach_for_phase(actuator.active_phase_id)
    other_app = next(
        actuator._get_approach_for_phase(p)
        for p in actuator.phases
        if actuator._get_approach_for_phase(p) != active_app
    )
    call_at = 100.0  # rest in green for 100 s, then a vehicle waits on red
    for t in range(0, 300):
        waiting = 10.0 if t >= call_at else 0.0
        snap = IntersectionSnapshot(
            timestamp=float(t),
            lane_snapshots={"L1": LaneQueueSnapshot("L1", active_app, flowing_count=1, avg_speed_km_h=50.0)},
            approach_halted_pcu={active_app: 0.0, other_app: waiting},
        )
        actuator.step(float(t), snap)
        if actuator.current_aspect != SignalAspect.GREEN:
            break
    max_outs = [e for e in actuator.events_log if e.reason == DecisionReason.MAX_OUT]
    assert max_outs and max_outs[0].timestamp == pytest.approx(call_at + 30.0)


def test_phases_without_demand_are_skipped():
    """L1: 4 single-approach phases, demand only on West (P4). Leaving P1, the old
    controller gave P2 and P3 7 s of green each with nobody waiting."""
    from src.decision.intersection import Approach, Intersection, Phase

    inter = Intersection(
        name="four-phase",
        approaches={a: Approach(id=a, label=a) for a in ("North", "East", "South", "West")},
        phases=[Phase("P1", "North"), Phase("P2", "East"), Phase("P3", "South"), Phase("P4", "West")],
    )
    act = AdaptiveActuator(inter, min_green=7.0, max_green=30.0)
    greens = set()
    for t in range(0, 60):
        snap = IntersectionSnapshot(timestamp=float(t), lane_snapshots={},
                                    approach_halted_pcu={"North": 0.0, "East": 0.0, "South": 0.0, "West": 5.0})
        st = act.step(float(t), snap)
        if st.active_aspect == SignalAspect.GREEN:
            greens.add(st.active_phase_id)
    assert "P4" in greens
    assert not ({"P2", "P3"} & greens), greens


def test_backward_timestamp_does_not_freeze_the_controller(test_intersection):
    act = AdaptiveActuator(test_intersection)
    for t in range(0, 30):
        act.step(float(t))
    aspects = {act.step(float(t)).active_aspect for t in range(0, 200)}  # clock restarted at 0
    assert len(aspects) >= 1 and act.step(200.0) is not None
    act2 = AdaptiveActuator(test_intersection)
    act2._transition_to(SignalAspect.YELLOW, 100.0, DecisionReason.GAP_OUT, "test", 0.0)
    seen = [act2.step(float(t)).active_aspect for t in range(0, 20)]  # timestamps < 100
    assert SignalAspect.GREEN in seen  # was stuck in yellow for 100+ s


def test_wasted_green_is_measured_not_assumed():
    """F6: the dashboard added a fixed 8.5 s per gap-out."""
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    from app.components.charts import compute_wasted_green_saved
    from src.decision.actuator import ActuationEvent

    ev = [
        ActuationEvent(0.0, "P1", "P1", SignalAspect.GREEN, DecisionReason.PHASE_START, "", 0.0),
        ActuationEvent(12.0, "P1", "P1", SignalAspect.YELLOW, DecisionReason.GAP_OUT, "", 3.0),
        ActuationEvent(18.0, "P2", "P2", SignalAspect.GREEN, DecisionReason.PHASE_START, "", 0.0),
        ActuationEvent(48.0, "P2", "P2", SignalAspect.YELLOW, DecisionReason.MAX_OUT, "", 3.0),
    ]
    saved = compute_wasted_green_saved(SimpleNamespace(actuator_events=ev), max_green=30.0)
    assert saved == pytest.approx(18.0)  # only the gap-out: 30 - 12
