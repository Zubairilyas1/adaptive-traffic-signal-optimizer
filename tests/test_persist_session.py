"""Session telemetry is actually saved (tracker M3)."""

from __future__ import annotations

from src import config
from src.analysis.kinematics import KinematicLaneCounter
from src.analysis.roi import LaneROI
from src.db.database import persist_session, query_telemetry
from src.decision.actuator import AdaptiveActuator
from src.decision.intersection import load_intersection


def test_persist_session_writes_rows():
    inter = load_intersection(config.ROOT / "configs" / "intersections" / "default.json")
    rois = [LaneROI(lane_id="L1", approach=inter.phases[0].approach, polygon=[(0, 0), (500, 0), (500, 500), (0, 500)])]
    kc = KinematicLaneCounter(rois, frame_size=(768, 432))
    act = AdaptiveActuator(inter)
    for k in range(40):
        snap = kc.update([{"track_id": 1, "bbox": (100, 100, 140, 150 + k), "class_name": "car"}], timestamp=k * 0.5)
        act.step(k * 0.5, snapshot=snap)
    n_rows, _ = persist_session(inter.name, kc.timeline_history, act.events_log)
    assert n_rows > 0
    assert len(query_telemetry(inter.name)) > 0  # was 0: `intersection.id` raised and was swallowed
