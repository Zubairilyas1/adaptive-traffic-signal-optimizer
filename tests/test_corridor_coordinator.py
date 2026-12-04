"""Unit and Integration Tests for Corridor Green-Wave Coordination and Offset Optimization."""

import pytest

from src.decision.corridor_coordinator import (
    CorridorCoordinator,
    CorridorTelemetry,
    RobertsonPlatoonParams,
)
from src.decision.nema_dual_ring import NEMAPhase
from src.sumo.corridor_network import ArterialCorridorConfig


def test_robertson_platoon_dispersion():
    """Verifies that Robertson's platoon dispersion model calculates physically sound values."""
    params = RobertsonPlatoonParams(alpha=0.35, beta=0.80)

    # At travel_time = 0, no dispersion occurs (F = 1.0)
    assert params.smoothing_factor(0.0) == 1.0

    # At travel_time = 32.0s (400m at 45 km/h):
    # F = 1 / (1 + 0.35 * 0.80 * 32.0) = 1 / (1 + 8.96) = 1 / 9.96 ~= 0.1004
    f_32 = params.smoothing_factor(32.0)
    assert 0.09 < f_32 < 0.12

    # Verify flow smoothing
    upstream_peak = 1800.0  # Dense departing platoon
    prev_downstream = 400.0  # Ambient downstream flow
    downstream_arr = params.disperse_flow(upstream_peak, prev_downstream, travel_time_s=32.0)

    assert prev_downstream < downstream_arr < upstream_peak
    assert round(downstream_arr, 1) == round(f_32 * upstream_peak + (1.0 - f_32) * prev_downstream, 1)


def test_corridor_theoretical_offsets():
    """Verifies that ideal progression offsets for J1, J2, and J3 are computed accurately."""
    # d12 = 400m, d23 = 450m, v_prog = 45 km/h (12.5 m/s), C = 90s
    cfg = ArterialCorridorConfig(d12_m=400.0, d23_m=450.0, progression_speed_kmh=45.0, common_cycle_s=90.0)
    coordinator = CorridorCoordinator(cfg)

    offsets = coordinator.theoretical_offsets
    assert len(offsets) == 3

    # Junction 1 (North Gate) is origin: offset = 0.0s
    assert offsets["J1"] == 0.0

    # Junction 2 (Central Plaza): 400m / 12.5 m/s = 32.0s
    assert round(offsets["J2"], 1) == 32.0

    # Junction 3 (South Boulevard): (400m + 450m) / 12.5 m/s = 850 / 12.5 = 68.0s
    assert round(offsets["J3"], 1) == 68.0


def test_queue_clearance_offset_adjustment():
    """Verifies that residual queues advance the offset to clear waiting vehicles prior to platoon arrival."""
    coordinator = CorridorCoordinator()

    # Zero queue = no offset adjustment
    assert coordinator.compute_queue_clearance_adjustment("J2", queue_m=0.0) == 0.0

    # Queue of 30 meters = 6 cars * 1.9s = 11.4s clearance required
    adj_30 = coordinator.compute_queue_clearance_adjustment("J2", queue_m=30.0)
    assert round(adj_30, 1) == 11.4

    # Large queue clamps to maximum 18.0s to preserve stage boundaries
    adj_large = coordinator.compute_queue_clearance_adjustment("J2", queue_m=100.0)
    assert adj_large == 18.0


def test_corridor_step_and_telemetry():
    """Verifies that stepping the coordinator advances all 3 intersections and produces valid telemetry."""
    coordinator = CorridorCoordinator()

    # Step by 1.0 second
    telem = coordinator.step(dt=1.0)

    assert isinstance(telem, CorridorTelemetry)
    assert telem.corridor_time_s == 1.0
    assert telem.common_cycle_s == 90.0
    assert telem.bandwidth_efficiency_pct > 30.0
    assert len(telem.junctions) == 3

    # Check junction states
    j1_status = telem.junctions["J1"]
    assert j1_status.junction_id == "J1"
    assert j1_status.ring1_phase in range(1, 9)
    assert j1_status.ring2_phase in range(1, 9)

    t_dict = telem.to_dict()
    assert "junctions" in t_dict
    assert "J1" in t_dict["junctions"]
    assert "J2" in t_dict["junctions"]
    assert "J3" in t_dict["junctions"]


def test_corridor_emergency_preemption_wave():
    """Verifies that triggering corridor preemption broadcasts emergency wave across all 3 junctions."""
    coordinator = CorridorCoordinator()

    # Trigger Southbound preemption wave
    coordinator.trigger_corridor_preemption(target_phase=NEMAPhase.P6_SB_THROUGH)
    assert coordinator._corridor_preemption is True

    # Immediate step: J1 receives preemption immediately
    telem = coordinator.step(dt=0.5)
    assert telem.corridor_preemption_active is True
    assert telem.junctions["J1"].preemption_active is True

    # Clear preemption
    coordinator.clear_corridor_preemption()
    assert coordinator._corridor_preemption is False

    telem_cleared = coordinator.step(dt=0.5)
    assert telem_cleared.corridor_preemption_active is False


def test_ideal_offsets_give_full_green_bandwidth():
    """With offsets = travel time mod C, the band equals the whole arterial green."""
    c = CorridorCoordinator(measured_results={})
    assert c.progression_bandwidth_s(c.theoretical_offsets) == pytest.approx(c.arterial_green_s, abs=0.2)
    simultaneous = {j: 0.0 for j in c.theoretical_offsets}
    assert c.progression_bandwidth_s(simultaneous) < c.progression_bandwidth_s(c.theoretical_offsets)


def test_robertson_profile_conserves_volume_and_predicts_green_wave_benefit():
    params = RobertsonPlatoonParams()
    upstream = [1.0 if t < 33 else 0.0 for t in range(90)]
    downstream = params.downstream_profile(upstream, travel_time_s=32.0)
    assert sum(downstream) == pytest.approx(sum(upstream), rel=1e-3)  # dispersion keeps vehicles
    assert max(downstream) < 1.0  # platoon peak is flattened

    c = CorridorCoordinator(measured_results={})
    simultaneous = {j: 0.0 for j in c.theoretical_offsets}
    assert c.predicted_arrivals_on_green_pct(c.theoretical_offsets) > c.predicted_arrivals_on_green_pct(simultaneous)


def test_telemetry_never_reports_unmeasured_kpis():
    """No hardcoded stops/travel-time KPIs: None unless a measured result is supplied."""
    telem = CorridorCoordinator(measured_results={}).step(dt=1.0)
    assert telem.stops_avoided_pct is None and telem.delay_reduction_pct is None

    measured = {"stops_reduction_pct": 12.3, "travel_time_reduction_pct": 4.5}
    telem = CorridorCoordinator(measured_results=measured).step(dt=1.0)
    assert telem.stops_avoided_pct == 12.3 and telem.delay_reduction_pct == 4.5


def _legal_sequence(states):
    """green -> (same green | yellow); yellow -> (yellow | all-red); never green -> other green."""
    for (p0, i0), (p1, i1) in zip(states, states[1:]):
        if i0 == "GREEN" and i1 == "GREEN":
            assert p0 == p1, (p0, p1)
        if i0 == "YELLOW_CHANGE":
            assert i1 in ("YELLOW_CHANGE", "ALL_RED_CLEARANCE", "RED_HOLD"), (i0, i1)


def test_reported_signal_follows_the_coordinated_plan_with_clearances():
    """M5: telemetry used to flip arterial/cross green with no yellow or all-red."""
    c = CorridorCoordinator()
    seq = {j: [] for j in ("J1", "J2", "J3")}
    first_green = {}
    for k in range(int(2 * c.common_cycle_s / 0.5)):
        tel = c.step(dt=0.5)
        for jid, st in tel.junctions.items():
            seq[jid].append((st.ring1_phase, st.ring1_interval))
            if st.is_coordinated_green and jid not in first_green:
                first_green[jid] = tel.corridor_time_s
    for jid, s in seq.items():
        _legal_sequence(s)
        assert any(i == "YELLOW_CHANGE" for _, i in s) and any(i == "ALL_RED_CLEARANCE" for _, i in s)
    # arterial green opens at each junction's offset (within one step)
    for jid in ("J2", "J3"):
        expected = c.effective_offsets[jid] % c.common_cycle_s
        assert abs(first_green[jid] - expected) <= 1.0 or first_green[jid] <= 1.0


def test_preemption_reports_the_controllers_real_state():
    c = CorridorCoordinator()
    for _ in range(40):
        c.step(dt=0.5)
    c.trigger_corridor_preemption(target_phase=NEMAPhase.P6_SB_THROUGH)
    seq = []
    for _ in range(120):
        tel = c.step(dt=0.5)
        st, ctrl = tel.junctions["J1"], c.controllers["J1"]
        assert (st.ring1_phase, st.ring1_interval) == (ctrl.ring1_phase.value, ctrl.ring1_interval.value)
        seq.append((st.ring1_phase, st.ring1_interval))
    _legal_sequence(seq)
