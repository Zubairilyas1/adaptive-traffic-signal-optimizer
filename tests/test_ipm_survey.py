"""Surveyed IPM calibration (Studio 01) and frame-size scaling of the default."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from src.analysis.ipm import IPMTransformer
from src.analysis.kinematics import KinematicLaneCounter, VehicleKinematics
from src.analysis.roi import LaneROI

W_M, L_M = 7.0, 40.0
# A synthetic camera: ground rectangle (metres) -> pixel corners of a 1280x720 frame.
GROUND = np.float32([[0, L_M], [W_M, L_M], [W_M, 0], [0, 0]])
PIXELS = np.float32([[560, 200], [720, 200], [1100, 690], [180, 690]])
H_TRUE = cv2.getPerspectiveTransform(GROUND, PIXELS)  # ground -> pixel


def _to_pixel(x: float, y: float) -> tuple[float, float]:
    p = cv2.perspectiveTransform(np.float32([[[x, y]]]), H_TRUE)[0][0]
    return float(p[0]), float(p[1])


def test_survey_recovers_ground_coordinates():
    ipm = IPMTransformer.from_survey(PIXELS.tolist(), W_M, L_M, img_shape=(1280, 720))
    for x, y in [(1.0, 5.0), (3.5, 20.0), (6.0, 35.0)]:
        gx, gy = ipm.pixel_to_ground(*_to_pixel(x, y))
        assert gx == pytest.approx(x, abs=0.02) and gy == pytest.approx(y, abs=0.02)


def test_survey_speed_is_correct_at_any_distance():
    """A car at 10 m/s reads 36 km/h near and far once the camera is calibrated."""
    ipm = IPMTransformer.from_survey(PIXELS.tolist(), W_M, L_M, img_shape=(1280, 720))
    for y0 in (2.0, 25.0):
        veh = VehicleKinematics(track_id=1, class_name="car", ground_fn=ipm.pixel_to_ground)
        for k in range(40):
            t = k / 10.0
            veh.update(_to_pixel(3.5, y0 + 10.0 * t * (1 if y0 < 10 else -1)), t)
        assert veh.speed_km_h == pytest.approx(36.0, rel=0.08)


def test_survey_rejects_points_in_the_wrong_order():
    bowtie = [PIXELS[0], PIXELS[1], PIXELS[3], PIXELS[2]]
    with pytest.raises(ValueError):
        IPMTransformer.from_survey([list(p) for p in bowtie], W_M, L_M, img_shape=(1280, 720))


def test_calibration_round_trips_through_json_dict():
    ipm = IPMTransformer.from_survey(PIXELS.tolist(), W_M, L_M, img_shape=(1280, 720))
    again = IPMTransformer.from_dict(ipm.to_dict())
    assert again.pixel_to_ground(640, 500) == pytest.approx(ipm.pixel_to_ground(640, 500))


def _rois():
    return [LaneROI(lane_id="L1", approach="N", polygon=[(0, 0), (1280, 0), (1280, 720), (0, 720)])]


def test_default_ground_plane_is_scaled_to_the_real_frame():
    """Regression: the default trapezoid assumed 768x432 even for 1280x720 video."""
    counter = KinematicLaneCounter(_rois())
    counter.update([], timestamp=0.0, frame_size=(1280, 720))
    assert (counter.ipm.img_width, counter.ipm.img_height) == (1280, 720)
    # the near-left corner of the default plane must sit inside the real frame
    u, v = counter.ipm.ground_to_pixel(0.0, 0.0)
    assert 0 < u < 1280 and 600 < v <= 720


def test_surveyed_calibration_is_not_overridden_by_frame_size():
    ipm = IPMTransformer.from_survey(PIXELS.tolist(), W_M, L_M, img_shape=(1280, 720))
    counter = KinematicLaneCounter(_rois(), ipm_transformer=ipm)
    counter.update([], timestamp=0.0, frame_size=(640, 360))
    assert counter.ipm is ipm


def test_frame_size_in_constructor_does_not_crash():
    """Regression: set_frame_size() ran before self.vehicles existed (render_annotated_video crashed)."""
    counter = KinematicLaneCounter(_rois(), frame_size=(1280, 720))
    assert (counter.ipm.img_width, counter.ipm.img_height) == (1280, 720)


def test_far_edge_extrapolation_is_clipped():
    """H10: the top rows of the frame mapped to ~129 m (0.62 m/px) and gave 400 km/h."""
    ipm = IPMTransformer(img_shape=(768, 432))
    far_y = max(p[1] for p in ipm.calibration.ground_points)
    for v in (0, 20, 60):
        _, y = ipm.pixel_to_ground(384, v)
        assert y <= far_y * 1.1 + 1e-6


def test_track_jump_does_not_create_absurd_speed():
    """An ID switch / box jump of 100 m in 0.1 s must not be reported as 3600 km/h."""
    veh = VehicleKinematics(track_id=1, class_name="car", ground_fn=lambda u, v: (u, v))
    t = 0.0
    for k in range(10):
        veh.update((0.0, 1.0 * k), t)  # 10 m/s
        t += 0.1
    veh.update((0.0, 109.0), t)  # glitch
    assert veh.speed_km_h < 216.0


def test_birds_eye_view_has_metric_size():
    """P4: the calibration panel shows a top-down warp at 12 px per metre."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    from app.components.ipm_editor import _birds_eye

    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    ipm = IPMTransformer.from_survey(PIXELS.tolist(), W_M, L_M, img_shape=(1280, 720))
    bev = _birds_eye(frame, ipm, L_M, W_M)
    assert bev.shape[:2] == (int(L_M * 12), int(W_M * 12))


def test_click_picker_plot_area_is_exactly_the_image():
    """P8: the click grid and the frame image must cover the same pixels.

    Streamlit's stretch/autosize shrank the plot to ~197 px while the image stayed
    640 px wide, and the theme took 20 px off the height, so clicks were mapped to
    the wrong frame pixels (measured in a browser: up to 160 px off).
    """
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    from app.components.click_picker import picker_chart

    import altair as alt

    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    with alt.data_transformers.disable_max_rows():  # Streamlit lifts this limit too
        spec = picker_chart(frame, marks=[(100.0, 100.0)], width_px=460).to_dict()
    assert spec["width"] == 460 and spec["height"] == int(460 * 720 / 1280)
    assert spec["padding"] == 0 and spec["autosize"]["type"] == "none"
    for layer in spec["layer"]:
        enc = layer["encoding"]
        assert enc["x"].get("axis", "missing") is None and enc["y"].get("axis", "missing") is None
        if layer["mark"]["type"] == "image":
            assert layer["mark"]["width"] == spec["width"] and layer["mark"]["height"] == spec["height"]
