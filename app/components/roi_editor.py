"""ROI editor: preset selection + editable polygons with a visual overlay."""

from __future__ import annotations

import _bootstrap  # noqa: F401

import cv2
import numpy as np
import pandas as pd
import streamlit as st

from app.components.state import get_rois
from app.components.video import draw_rois, first_frame
from app.utils import list_roi_presets, list_sample_clips, rois_from_json
from src.analysis.roi import LaneROI
from src import config


def _to_df(rois: list[LaneROI]) -> pd.DataFrame:
    rows = []
    for r in rois:
        poly = r.polygon[:4]
        row = {"lane_id": r.lane_id, "approach": r.approach}
        for i in range(4):
            x, y = poly[i] if i < len(poly) else (0.0, 0.0)
            row[f"x{i + 1}"] = int(x)
            row[f"y{i + 1}"] = int(y)
        rows.append(row)
    return pd.DataFrame(rows)


def _from_df(df: pd.DataFrame, base: dict[str, LaneROI]) -> list[LaneROI]:
    rois: list[LaneROI] = []
    for _, row in df.iterrows():
        raw_id = row.get("lane_id")
        if pd.isna(raw_id):
            continue
        lane_id = str(raw_id).strip()
        if not lane_id or lane_id.lower() == "none":
            continue
        coords: list[tuple[float, float]] = []
        valid = True
        for i in range(4):
            vx, vy = row.get(f"x{i + 1}"), row.get(f"y{i + 1}")
            if pd.isna(vx) or pd.isna(vy):
                valid = False
                break
            fx, fy = float(vx), float(vy)
            if not (np.isfinite(fx) and np.isfinite(fy)):
                valid = False
                break
            coords.append((fx, fy))
        if not valid:
            continue
        raw_app = row.get("approach")
        approach = "" if pd.isna(raw_app) else str(raw_app).strip()
        b = base.get(lane_id)
        rois.append(LaneROI(
            lane_id=lane_id,
            approach=approach or (b.approach if b else "N"),
            polygon=coords,
            buffer_px=b.buffer_px if b else 3.0,
            hysteresis_frames=b.hysteresis_frames if b else 3,
        ))
    return rois


def default_rois() -> list[LaneROI]:
    """Load default benchmark ROIs matching example.json or fourway."""
    presets = list_roi_presets()
    for p in presets:
        if "example" in str(p).lower():
            return get_rois(str(p))
    for p in presets:
        if "fourway" in str(p).lower():
            return get_rois(str(p))
    return get_rois(str(presets[0])) if presets else []


def _background() -> np.ndarray:
    """A frame to draw ROIs on: uploaded image, sample clip frame, or blank."""
    up = st.file_uploader("Background image (optional) — a frame of your footage",
                          type=["jpg", "jpeg", "png"], key="roi_bg")
    if up is not None:
        arr = cv2.imdecode(np.frombuffer(up.getvalue(), np.uint8), cv2.IMREAD_COLOR)
        if arr is not None:
            st.session_state["roi_bg_size"] = (arr.shape[1], arr.shape[0])
            return arr

    clips = list_sample_clips()
    if clips:
        names = ["(blank canvas)"] + [c.name for c in clips]
        choice = st.selectbox("Background frame from clip", names, key="roi_bg_clip")
        if choice != "(blank canvas)":
            clip = config.SAMPLES_DIR / choice
            frame = first_frame(clip)
            if frame is not None:
                st.session_state["roi_bg_size"] = (frame.shape[1], frame.shape[0])
                return frame

    w, h = st.session_state.get("roi_bg_size", (1280, 720))
    return np.full((h, w, 3), 45, dtype=np.uint8)


TOPOLOGY_INTERSECTION_MAP = {
    "preset_single_road.json": "single_road.json",
    "preset_twoway_corridor.json": "twoway_corridor.json",
    "preset_t_junction.json": "t_junction.json",
    "preset_fourway_crossroad.json": "fourway_crossroad.json",
}


def render_roi_editor() -> tuple[list[LaneROI], str]:
    presets = list_roi_presets()
    if not presets:
        st.error("No ROI presets found under configs/rois/.")
        return [], ""

    names = [p.name for p in presets]
    choice = st.selectbox(
        "Road Topology / Lane Preset",
        names,
        index=0,
        key="roi_preset",
        help="Select the road geometry matching your video (Single Road, Two-Way, T-Junction, or 4-Way).",
    )
    path = presets[names.index(choice)]
    base_rois = get_rois(str(path))

    # Auto-link matching intersection config if available
    matched_inter = TOPOLOGY_INTERSECTION_MAP.get(choice)
    if matched_inter:
        target_inter = config.ROOT / "configs" / "intersections" / matched_inter
        if target_inter.exists():
            st.session_state["intersection_path"] = str(target_inter)

    # A custom JSON replaces the preset entirely. It is saved to disk and its own
    # path is returned, so the analysis scales it from ITS frame_width/height.
    # (Before, the preset path was returned: 1280x720 custom lanes were rescaled
    # as if drawn at the preset's 768x432, and the table kept showing the preset.)
    with st.expander("Load a custom ROI JSON"):
        upload = st.file_uploader("ROI .json", type="json", key="roi_upload")
        if upload is not None:
            try:
                text = upload.getvalue().decode("utf-8")
                custom = rois_from_json(text)
                custom_dir = config.DATA_DIR / "rois_custom"
                custom_dir.mkdir(parents=True, exist_ok=True)
                custom_path = custom_dir / upload.name
                custom_path.write_text(text, encoding="utf-8")
                path, base_rois = custom_path, custom
                st.success(f"Custom ROI loaded: {len(custom)} lanes from {upload.name} "
                           "(replaces the preset above).")
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not parse ROI JSON: {exc}")

    st.caption("Each lane is a 4-vertex polygon in **frame pixel** coordinates.")
    df = _to_df(base_rois)
    edited = st.data_editor(
        df, width="stretch", num_rows="dynamic", key=f"roi_editor_{path.stem}",
    )

    rois = _from_df(edited, {r.lane_id: r for r in base_rois})

    st.markdown("**ROI preview** (polygons drawn on the background frame)")
    bg = _background()
    overlay = draw_rois(bg, rois)
    st.image(overlay, channels="BGR", width="stretch")

    return rois, str(path)
