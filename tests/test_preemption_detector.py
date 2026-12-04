"""Emergency-vehicle detector and early release (tracker M7, M8)."""

from __future__ import annotations

import pytest

from src.analysis.preemption import (
    EmergencyPreemptionDetector,
    PreemptionCoordinator,
    PreemptionRequest,
    PreemptionState,
)


class _FixedDistance:
    def __init__(self, d):
        self.d = d

    def distance_to_stopline_meters(self, bbox):
        return self.d


def _amb(tid=1, speed=40.0):
    return {"track_id": tid, "class_name": "ambulance", "bbox": (0, 0, 10, 10), "speed_km_h": speed, "approach": "N"}


@pytest.mark.parametrize("name,expected", [
    ("ambulance", True), ("Fire-Truck", True), ("fire engine", True), ("police car", True),
    ("fire hydrant", False), ("firefly", False), ("car", False), ("bus", False),
])
def test_class_matching_uses_whole_words(name, expected):
    assert EmergencyPreemptionDetector().is_emergency_class(name) is expected


def test_parked_or_distant_ambulance_does_not_trigger():
    d = EmergencyPreemptionDetector()
    far = _FixedDistance(500.0)
    near = _FixedDistance(30.0)
    for k in range(10):
        assert d.update([_amb(speed=40.0)], k * 0.1, ipm_transformer=far) == []   # 500 m away
    d2 = EmergencyPreemptionDetector()
    for k in range(10):
        assert d2.update([_amb(speed=0.0)], k * 0.1, ipm_transformer=near) == []  # parked


def test_min_consecutive_frames_is_exact():
    d = EmergencyPreemptionDetector(min_consecutive_frames=1)
    assert len(d.update([_amb()], 0.0, ipm_transformer=_FixedDistance(30.0))) == 1


def test_one_missed_frame_keeps_request_and_departure_clears_it():
    d = EmergencyPreemptionDetector(min_consecutive_frames=3, lost_grace_s=1.0)
    ipm = _FixedDistance(30.0)
    for k in range(3):
        d.update([_amb()], k * 0.1, ipm_transformer=ipm)
    assert 1 in d.active_requests
    d.update([], 0.35, ipm_transformer=ipm)          # one missed detection
    assert 1 in d.active_requests and d.cleared_requests == []
    d.update([], 1.5, ipm_transformer=ipm)           # gone for > grace: it has passed
    assert 1 not in d.active_requests
    assert [r.track_id for r in d.cleared_requests] == [1]


def test_vehicle_passed_ends_hold_early():
    c = PreemptionCoordinator(post_passage_hold_s=2.0, max_preempt_duration_s=45.0)
    c.trigger_preemption(PreemptionRequest(1, "ambulance", "N", 40, 30, 3, 0), current_phase=0)
    assert c.state == PreemptionState.PREEMPTING
    for _ in range(5):
        c.step(1.0)
    c.vehicle_passed()
    states = [c.step(1.0)[0] for _ in range(4)]
    assert states[0] == PreemptionState.RECOVERING
    assert states[-1] == PreemptionState.IDLE  # not held until the 45 s timeout


def test_vehicle_passed_during_clearing_still_completes_clearance():
    c = PreemptionCoordinator()
    c.trigger_preemption(PreemptionRequest(1, "ambulance", "E", 40, 30, 3, 0), current_phase=0)
    assert c.state == PreemptionState.CLEARING
    c.vehicle_passed()
    seen = []
    for _ in range(12):
        st, _, _ = c.step(0.5)
        seen.append((st, c.clearing_aspect))
    assert seen[0][0] == PreemptionState.CLEARING  # the change interval is never cut
    assert any(s == PreemptionState.RECOVERING for s, _ in seen)
    assert all(s != PreemptionState.PREEMPTING for s, _ in seen)
