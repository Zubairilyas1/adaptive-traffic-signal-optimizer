"""Clip duration and fps handling (tracker L5, L6)."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from src.analysis.roi import LaneROI
from src.inference.analyze_video import count_clip

ROIS = [LaneROI(lane_id="L1", approach="North", polygon=[(0, 0), (64, 0), (64, 48), (0, 48)])]


def _write_clip(path, n_frames: int, fps: float = 10.0):
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
    for k in range(n_frames):
        w.write(np.full((48, 64, 3), k * 10 % 255, dtype=np.uint8))
    w.release()


class _Result:
    orig_shape = (48, 64)

    def plot(self):
        return np.zeros((48, 64, 3), dtype=np.uint8)


class _FakeDetector:
    def __init__(self, n_frames):
        self.n = n_frames

    def track_video(self, source, stride=1):
        for i in range(0, self.n, stride):
            yield i, _Result()

    def result_to_dicts(self, result):
        return []


def test_duration_counts_every_frame(tmp_path):
    """L6: 5 frames at 10 fps last 0.5 s; last_idx/fps gave 0.4 s (+25 % flow)."""
    clip = tmp_path / "c.mp4"
    _write_clip(clip, 5)
    counts = count_clip(_FakeDetector(5), clip, ROIS, stride=1, fps=10.0)
    assert counts.duration_s == pytest.approx(0.5)


def test_single_frame_clip_has_positive_duration(tmp_path):
    clip = tmp_path / "one.mp4"
    _write_clip(clip, 1)
    counts = count_clip(_FakeDetector(1), clip, ROIS, stride=1, fps=10.0)
    assert counts.duration_s > 0  # was 0 -> "Clip duration is zero"


def test_run_on_video_probes_fps_when_missing(tmp_path):
    """L5: fps=None used frame numbers as seconds (duration 376 s for a 30 s clip)."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    from app.components.video import run_on_video

    clip = tmp_path / "c.mp4"
    _write_clip(clip, 20, fps=10.0)
    counts, _ = run_on_video(_FakeDetector(20), clip, ROIS, stride=1, fps=None)
    assert counts.duration_s == pytest.approx(2.0, rel=0.05)


def test_run_on_video_reports_progress(tmp_path):
    """F18: the batch run had no progress feedback."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    from app.components.video import run_on_video

    clip = tmp_path / "c.mp4"
    _write_clip(clip, 20, fps=10.0)
    seen = []
    run_on_video(_FakeDetector(20), clip, ROIS, stride=1, fps=10.0, progress=seen.append)
    assert seen and seen[-1] == 1.0 and seen == sorted(seen)
