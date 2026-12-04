"""Click on a video frame to pick a pixel coordinate (no extra dependency).

The frame is drawn as an Altair image layer under an invisible grid of points; a
click selects the nearest grid point and st.altair_chart(on_select="rerun")
returns its pixel coordinates. Grid spacing sets the precision (default 6 px).
"""

from __future__ import annotations

import base64

import altair as alt
import cv2
import numpy as np
import pandas as pd
import streamlit as st


def picker_chart(frame_bgr: np.ndarray, marks: list[tuple[float, float]] | None = None,
                 grid_px: int = 6, width_px: int = 460) -> alt.LayerChart:
    """Layered chart: the frame image exactly covering the plot area, plus a click grid."""
    h, w = frame_bgr.shape[:2]
    ok, png = cv2.imencode(".png", frame_bgr)
    url = "data:image/png;base64," + base64.b64encode(png.tobytes()).decode()
    disp_h = int(width_px * h / w)

    xs = np.arange(0, w, grid_px)
    ys = np.arange(0, h, grid_px)
    gx, gy = np.meshgrid(xs, ys)
    grid = pd.DataFrame({"x": gx.ravel(), "y": gy.ravel()})

    x_scale = alt.Scale(domain=[0, w], nice=False)
    y_scale = alt.Scale(domain=[h, 0], nice=False)  # image rows grow downwards
    image = alt.Chart(pd.DataFrame({"url": [url], "x": [w / 2], "y": [h / 2]})).mark_image(
        width=width_px, height=disp_h, align="center", baseline="middle").encode(
        x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), url="url:N")
    pick = alt.selection_point(name="pick", on="click", nearest=True, fields=["x", "y"])
    points = alt.Chart(grid).mark_point(opacity=0.0, size=grid_px ** 2).encode(
        x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None)).add_params(pick)
    layers = [image, points]
    if marks:
        mk = pd.DataFrame({"x": [m[0] for m in marks], "y": [m[1] for m in marks],
                           "n": [str(i + 1) for i in range(len(marks))]})
        layers.append(alt.Chart(mk).mark_circle(size=90, color="#22c55e", stroke="white", strokeWidth=1.5).encode(
            x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None)))
        layers.append(alt.Chart(mk).mark_text(dx=9, dy=-9, color="#22c55e", fontWeight="bold").encode(
            x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="n:N"))
    # The plot area must be exactly the image: with Streamlit's default stretch/autosize,
    # Vega shrank the plot to ~197 px (offset 148 px) while the image stayed 640 px wide,
    # so clicks were mapped to the wrong pixels. Fixed size, no padding, no autosize.
    return (alt.layer(*layers)
            .properties(width=width_px, height=disp_h, padding=0, autosize=alt.AutoSizeParams(type="none"))
            .configure_view(stroke=None))


def click_pixel(frame_bgr: np.ndarray, key: str, marks: list[tuple[float, float]] | None = None,
                grid_px: int = 6, width_px: int = 460) -> tuple[float, float] | None:
    """Show the frame; return (x, y) in frame pixels of the latest click, or None."""
    chart = picker_chart(frame_bgr, marks, grid_px, width_px)
    # theme=None: the Streamlit chart theme shrank the plot height by 20 px (y clicks off by ~8%)
    event = st.altair_chart(chart, on_select="rerun", selection_mode="pick", key=key, width="content", theme=None)
    sel = (event or {}).get("selection", {}).get("pick") if isinstance(event, dict) else \
        getattr(getattr(event, "selection", None), "pick", None)
    if sel:
        pt = sel[0] if isinstance(sel, list) else sel
        try:
            return float(pt["x"]), float(pt["y"])
        except (KeyError, TypeError):
            return None
    return None
