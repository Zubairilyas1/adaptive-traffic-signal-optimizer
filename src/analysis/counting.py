"""Per-lane vehicle counting with track-id de-duplication."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, Optional

from src import config
from src.analysis.roi import LaneROI, ZoneEventType, ZoneTracker


def _field(det: Any, name: str, default: Any = None) -> Any:
    """Read a field from a dict or an object (e.g. Detection)."""
    if isinstance(det, dict):
        return det.get(name, default)
    return getattr(det, name, default)


class LaneCounter:
    """Counts each tracked vehicle ONCE, in the first lane it is confirmed in.

    Counting once per lane double-counted vehicles that changed lane or crossed
    overlapping lane polygons (35% of tracks on a real clip), and the approach
    totals that feed the signal plan added those duplicates up.
    """

    def __init__(self, rois: Iterable[LaneROI]):
        self.rois = list(rois)
        self.lane_approach = {r.lane_id: r.approach for r in self.rois}
        self.tracker = ZoneTracker(self.rois)
        self._visited: set[tuple[int, str]] = set()
        self._counted_tracks: set[int] = set()
        self._counted_lane: dict[int, str] = {}       # track -> lane it was counted in
        self._class_votes: dict[int, dict[str, float]] = defaultdict(lambda: defaultdict(float))

    def update(self, detections: Iterable[Any], timestamp: float = 0.0) -> None:
        for det in detections:
            track_id = _field(det, "track_id")
            bbox = _field(det, "bbox")
            class_name = _field(det, "class_name", "unknown")
            if track_id is None or bbox is None:
                continue  # untracked detections cannot be de-duplicated
            # The class flickers frame to frame (a truck reads car/truck/bus); vote over
            # the whole track instead of trusting the frame in which it was counted.
            # Votes are weighted by box area: a distant truck is small and often read as a
            # car (measured: 270 "car" vs 129 "truck" frames for one skip truck), while the
            # large near views are the reliable ones.
            x1, y1, x2, y2 = (float(v) for v in bbox)
            area = max(1.0, (x2 - x1) * (y2 - y1))
            self._class_votes[int(track_id)][config.canonical_class(class_name)] += area

            for event in self.tracker.update(int(track_id), bbox, timestamp):
                if event.event_type is not ZoneEventType.ENTER:
                    continue
                self._visited.add((event.track_id, event.lane_id))
                if event.track_id in self._counted_tracks:
                    continue  # already counted in an earlier lane
                self._counted_tracks.add(event.track_id)
                self._counted_lane[event.track_id] = event.lane_id

    def class_of(self, track_id: int) -> str:
        """Area-weighted majority class over every detection of the track."""
        votes = self._class_votes.get(track_id)
        if not votes:
            return "unknown"
        return max(votes.items(), key=lambda kv: kv[1])[0]

    @property
    def counts(self) -> dict[str, dict[str, int]]:
        """lane -> class -> count, each counted track under its majority class."""
        out: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for tid, lane in self._counted_lane.items():
            out[lane][self.class_of(tid)] += 1
        return out

    def counts_by_lane(self) -> dict[str, dict[str, int]]:
        return {lane: dict(classes) for lane, classes in self.counts.items()}

    def counts_by_approach(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for lane, classes in self.counts.items():
            approach = self.lane_approach.get(lane, lane)
            for cls, n in classes.items():
                out[approach][cls] += n
        return {a: dict(c) for a, c in out.items()}

    def total_vehicles(self) -> int:
        return sum(sum(classes.values()) for classes in self.counts.values())

    def unique_tracks(self) -> int:
        return len(self._counted_tracks)
