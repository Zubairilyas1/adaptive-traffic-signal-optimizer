"""Each video pass must start from a clean ByteTrack state."""

from __future__ import annotations

from pathlib import Path

import cv2
import pytest

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "models" / "yolov8n_traffic_best.pt"
# a busy road clip (CC-BY, Karol Majek): the local cut, or the original sample
CLIP = next((p for p in (ROOT / "data" / "youtube" / "road_majek_60s.mp4",
                         ROOT / "data" / "samples" / "test_mnn3.webm") if p.exists()),
            ROOT / "data" / "youtube" / "road_majek_60s.mp4")


@pytest.mark.skipif(not (WEIGHTS.exists() and CLIP.exists()), reason="model or sample clip missing")
def test_second_video_pass_does_not_inherit_tracks(tmp_path):
    """Regression: with persist=True and a cached model, the second pass started
    with the first pass's tracks (the annotated video showed id:725 on frame 1)."""
    from src.models.detector import VehicleDetector

    # 40-frame excerpt keeps the test fast
    cap = cv2.VideoCapture(str(CLIP))
    fps = cap.get(cv2.CAP_PROP_FPS) or 12.0
    ok, frame = cap.read()
    h, w = frame.shape[:2]
    out = tmp_path / "short.mp4"
    wr = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    for _ in range(40):
        wr.write(frame)
        ok, frame = cap.read()
        if not ok:
            break
    wr.release(); cap.release()

    det = VehicleDetector(weights=WEIGHTS)

    def ids_of(source):
        seen = []
        for _, result in det.track_video(str(source), stride=1):
            if result.boxes.id is not None:
                seen.extend(int(i) for i in result.boxes.id.tolist())
        return seen

    first = ids_of(out)
    second = ids_of(out)
    assert first, "the clip should produce tracked vehicles"
    # same input, clean state -> identical ID sequence; without the reset the
    # second pass continued numbering (and matching) from the first pass
    assert second == first
