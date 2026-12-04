"""Counting regressions (tracker H5, M1)."""

from __future__ import annotations

from src.analysis.counting import LaneCounter
from src.analysis.roi import LaneROI

L1 = LaneROI(lane_id="N1", approach="North", polygon=[(0, 0), (100, 0), (100, 400), (0, 400)])
L2 = LaneROI(lane_id="N2", approach="North", polygon=[(100, 0), (200, 0), (200, 400), (100, 400)])


def _det(tid, x, y):
    return {"track_id": tid, "bbox": (x - 10, y - 20, x + 10, y), "class_name": "car"}


def test_lane_change_is_counted_once():
    """A car that drifts from lane N1 into N2 was counted in both lanes (35% of tracks on mnn3)."""
    c = LaneCounter([L1, L2])
    t = 0.0
    for k in range(30):
        x = 50 + k * 5  # crosses from N1 (x<100) into N2
        c.update([_det(7, x, 200)], timestamp=t)
        t += 1 / 12.5
    assert c.total_vehicles() == 1
    assert sum(c.counts_by_approach()["North"].values()) == 1


def test_count_does_not_depend_on_stride():
    """A vehicle in a lane for 8 raw frames is seen twice at stride 3; the old rule needed 3 sightings."""
    fps = 12.5
    track = []  # (frame_idx, x, y): inside N1 only for frames 10-17 (0.64 s)
    for f in range(30):
        y = 200 if 10 <= f <= 17 else 600
        track.append((f, 50, y))
    counts = []
    for stride in (1, 2, 3):
        c = LaneCounter([L1, L2])
        for f, x, y in track:
            if f % stride == 0:
                c.update([_det(1, x, y)], timestamp=f / fps)
        counts.append(c.total_vehicles())
    assert counts == [1, 1, 1], counts


def test_counted_class_is_the_area_weighted_majority_not_the_counting_frame():
    """YouTube road test: a skip truck read as 'car' while small/far (270 frames) and
    'truck' up close (129 frames) was counted as a car, and a truck counted in a frame
    labelled 'bus' became a bus. The class is now voted over the track, weighted by
    box area (near views dominate)."""
    from src.analysis.counting import LaneCounter
    from src.analysis.roi import LaneROI

    roi = LaneROI(lane_id="L1", approach="A", polygon=[(0, 0), (1000, 0), (1000, 1000), (0, 1000)])
    counter = LaneCounter([roi])
    t = 0.0
    for _ in range(30):  # far away: small boxes, labelled car
        counter.update([{"track_id": 7, "bbox": (500, 100, 530, 120), "class_name": "car"}], t); t += 0.1
    for _ in range(10):  # close: large boxes, labelled truck
        counter.update([{"track_id": 7, "bbox": (300, 400, 700, 800), "class_name": "truck"}], t); t += 0.1
    assert counter.counts_by_approach() == {"A": {"truck": 1}}


def test_detector_uses_class_agnostic_nms_by_default():
    """Per-class NMS kept 'bus' and 'truck' boxes on the same vehicle (two tracks, two counts)."""
    import inspect

    from src.models.detector import VehicleDetector

    assert inspect.signature(VehicleDetector.__init__).parameters["agnostic_nms"].default is True
