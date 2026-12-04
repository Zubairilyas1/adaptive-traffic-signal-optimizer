"""Camera ground-plane (IPM) calibration editor for Studio 01.

The operator marks 4 points on the road surface that form a real rectangle
(e.g. lane-marking corners): two on the stop line and two further up the road,
and enters the rectangle's measured width and length. That gives the homography
used for ground speeds (km/h) and queue lengths (m). Without it, a heuristic
default plane scaled to the frame is used, and the UI says so.
"""

from __future__ import annotations

import _bootstrap  # noqa: F401

import json

import cv2
import numpy as np
import pandas as pd
import streamlit as st

from src import config
from src.analysis.ipm import IPMTransformer

CALIB_DIR = config.DATA_DIR / "calibrations"
CORNERS = ["far-left", "far-right", "near-right (stop line)", "near-left (stop line)"]


def _calib_path(source_key: str):
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in source_key) or "default"
    return CALIB_DIR / f"studio01_{safe}.json"


def _default_points(w: int, h: int) -> list[tuple[int, int]]:
    d = IPMTransformer(img_shape=(w, h)).calibration.image_points
    return [(int(x), int(y)) for x, y in d]


def _preview(frame: np.ndarray, ipm: IPMTransformer, length_m: float, width_m: float) -> np.ndarray:
    """Draw the calibration quad plus 5 m distance lines projected back into the image."""
    vis = ipm.draw_calibration_polygon(frame)
    step = 5.0
    y = step
    while y < length_m:
        a = ipm.ground_to_pixel(0.0, y)
        b = ipm.ground_to_pixel(width_m, y)
        cv2.line(vis, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), (255, 200, 0), 1)
        cv2.putText(vis, f"{y:.0f} m", (int(b[0]) + 6, int(b[1]) + 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 200, 0), 1, cv2.LINE_AA)
        y += step
    for (u, v), name in zip(ipm.calibration.image_points, CORNERS):
        cv2.putText(vis, name.split(" ")[0], (int(u) + 6, int(v) - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 157), 1, cv2.LINE_AA)
    return vis


def _birds_eye(frame: np.ndarray, ipm: IPMTransformer, length_m: float, width_m: float) -> np.ndarray:
    """Top-down warp of the calibrated road rectangle with a 5 m grid.

    If the calibration is right, lane markings come out straight and parallel and
    vehicles keep a constant size along the road.
    """
    px_per_m = 12.0
    w, h = max(60, int(width_m * px_per_m)), max(120, int(length_m * px_per_m))
    bev = ipm.warp_perspective(frame, out_size=(w, h))
    for d in np.arange(5.0, length_m, 5.0):
        y = int(h * (1.0 - d / length_m))  # far edge at the top, stop line at the bottom
        cv2.line(bev, (0, y), (w - 1, y), (255, 200, 0), 1)
        cv2.putText(bev, f"{d:.0f}m", (2, max(10, y - 2)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 200, 0), 1, cv2.LINE_AA)
    return bev


def render_ipm_calibrator(frame: np.ndarray | None, source_key: str) -> tuple[IPMTransformer | None, str]:
    """Render the calibration expander.

    Returns (transformer, status). transformer is None when the heuristic
    default should be used (the lane counter then scales it to the frame).
    """
    h, w = (frame.shape[:2] if frame is not None else (720, 1280))
    path = _calib_path(source_key)
    saved = None
    if path.exists():
        try:
            saved = IPMTransformer.from_dict(json.loads(path.read_text(encoding="utf-8")))
            if (saved.img_width, saved.img_height) != (w, h):
                saved = None  # calibrated for another resolution
        except Exception:  # noqa: BLE001
            saved = None

    with st.expander("Camera ground-plane calibration (speeds in km/h, queues in m)",
                     expanded=False):
        mode = st.radio(
            "Ground plane",
            ["Surveyed 4-point calibration", "Heuristic default (uncalibrated)"],
            index=0 if saved is not None else 1,
            key=f"ipm_mode_{source_key}",
            horizontal=True,
        )
        if mode.startswith("Heuristic"):
            st.caption("A default 7 m x 50 m road plane scaled to the frame is used. "
                       "Speeds and queue lengths are approximate until you calibrate.")
            return None, "heuristic default (uncalibrated)"

        st.caption(
            "Mark 4 points on the road surface that form a rectangle in reality, such as lane-marking "
            "corners: two on the stop line and two further up the road. Enter its measured width and "
            f"the distance from the stop line to the far edge. Frame: {w} x {h} px."
        )
        if saved is not None:
            pts0 = [(int(x), int(y)) for x, y in saved.calibration.image_points]
            width0 = float(saved.calibration.ground_points[1][0])
            length0 = float(saved.calibration.ground_points[0][1])
        else:
            pts0, width0, length0 = _default_points(w, h), 7.0, 30.0

        c1, c2 = st.columns(2)
        width_m = c1.number_input("Rectangle width (m)", 1.0, 40.0, width0, 0.1, key=f"ipm_w_{source_key}")
        length_m = c2.number_input("Stop line to far edge (m)", 2.0, 200.0, length0, 0.5,
                                   key=f"ipm_l_{source_key}")
        # Points live in session state so clicks on the frame and table edits stay in sync.
        pts_key, ver_key = f"ipm_clickpts_{source_key}", f"ipm_ver_{source_key}"
        st.session_state.setdefault(pts_key, [list(p) for p in pts0])
        st.session_state.setdefault(ver_key, 0)

        if frame is not None:
            from app.components.click_picker import click_pixel

            corner = st.radio("Click the frame to place:", CORNERS, horizontal=True, key=f"ipm_corner_{source_key}")
            clicked = click_pixel(frame, key=f"ipm_click_{source_key}_{st.session_state[ver_key]}",
                                  marks=[tuple(p) for p in st.session_state[pts_key]])
            if clicked is not None:
                st.session_state[pts_key][CORNERS.index(corner)] = [round(clicked[0]), round(clicked[1])]
                st.session_state[ver_key] += 1  # refresh the table and clear the click
                st.rerun()

        cur = st.session_state[pts_key]
        table = st.data_editor(
            pd.DataFrame({"corner": CORNERS, "x_px": [p[0] for p in cur], "y_px": [p[1] for p in cur]}),
            disabled=["corner"], hide_index=True, width="stretch",
            key=f"ipm_pts_{source_key}_{st.session_state[ver_key]}",
        )
        pts = [(float(r.x_px), float(r.y_px)) for r in table.itertuples()]
        st.session_state[pts_key] = [list(p) for p in pts]
        try:
            ipm = IPMTransformer.from_survey(pts, width_m, length_m, img_shape=(w, h))
        except ValueError as exc:
            st.error(f"Invalid calibration: {exc}")
            return None, "heuristic default (calibration invalid)"

        if frame is not None:
            c_cam, c_bev = st.columns([3, 1])
            c_cam.image(_preview(frame, ipm, length_m, width_m), channels="BGR", width="stretch",
                        caption="Check: the 5 m lines should match real distances on the road.")
            c_bev.image(_birds_eye(frame, ipm, length_m, width_m), channels="BGR", width="stretch",
                        caption="Bird's-eye view: lanes should look parallel and evenly spaced.")
        if st.button("Save calibration for this source", key=f"ipm_save_{source_key}"):
            CALIB_DIR.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(ipm.to_dict(), indent=2), encoding="utf-8")
            st.success(f"Saved to {path.relative_to(config.ROOT)}")
        return ipm, "surveyed 4-point calibration"
