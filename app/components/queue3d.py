"""3D queue view: one column per approach, height = measured queue length (m)."""

from __future__ import annotations

import math

import pydeck as pdk
import streamlit as st

# approach name -> direction (dx, dy) from the junction centre
_DIRS = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
_DEG_PER_M = 1.0 / 111_000.0  # local metres -> degrees near (0, 0)


def queue_deck(queue_m: dict[str, float], halted_pcu: dict[str, float]) -> pdk.Deck:
    names = list(queue_m) or list(halted_pcu)
    rows = []
    for k, name in enumerate(names):
        d = _DIRS.get(str(name)[:1].upper())
        if d is None:  # unknown names: spread evenly on a circle
            a = 2 * math.pi * k / max(1, len(names))
            d = (math.cos(a), math.sin(a))
        r_m = 25.0
        q = float(queue_m.get(name, 0.0))
        pcu = float(halted_pcu.get(name, 0.0))
        heat = min(1.0, pcu / 15.0)
        rows.append({
            "approach": str(name), "queue_m": round(q, 1), "pcu": round(pcu, 1),
            "lon": d[0] * r_m * _DEG_PER_M, "lat": d[1] * r_m * _DEG_PER_M,
            "color": [int(40 + 215 * heat), int(185 - 120 * heat), 90, 220],
        })
    layer = pdk.Layer(
        "ColumnLayer", data=rows, get_position=["lon", "lat"], get_elevation="queue_m",
        elevation_scale=1.0, radius=6, get_fill_color="color", pickable=True, auto_highlight=True,
    )
    centre = pdk.Layer("ScatterplotLayer", data=[{"lon": 0.0, "lat": 0.0}], get_position=["lon", "lat"],
                       get_radius=8, get_fill_color=[148, 163, 184, 160])
    arm = 45.0 * _DEG_PER_M
    half = 4.0 * _DEG_PER_M  # 8 m wide road arms, drawn as flat rectangles
    roads = pdk.Layer("PolygonLayer", data=[
        {"poly": [[-arm, -half], [arm, -half], [arm, half], [-arm, half]]},
        {"poly": [[-half, -arm], [half, -arm], [half, arm], [-half, arm]]},
    ], get_polygon="poly", get_fill_color=[203, 213, 225, 160], stroked=False)
    labels = pdk.Layer("TextLayer", data=[{**r, "label": f"{r['approach']}: {r['queue_m']} m"} for r in rows],
                       get_position=["lon", "lat"], get_text="label", get_size=14, get_color=[30, 41, 59, 255],
                       get_pixel_offset=[0, 38], background=True, get_background_color=[255, 255, 255, 210])
    view = pdk.ViewState(latitude=0.0, longitude=0.0, zoom=18.6, pitch=55, bearing=30)
    return pdk.Deck(layers=[roads, centre, layer, labels], initial_view_state=view, map_style=None,
                    tooltip={"text": "{approach}: queue {queue_m} m, {pcu} PCU waiting"})


def render_queue_3d(snapshot) -> None:
    """Render the 3D queue towers for a kinematic snapshot (last frame of a run)."""
    if snapshot is None or not snapshot.approach_queue_m:
        st.caption("No queue measurements yet.")
        return
    st.pydeck_chart(queue_deck(snapshot.approach_queue_m, snapshot.approach_halted_pcu), height=320)
    st.caption("Column height = queue length in metres (from the ground-plane mapping); colour = waiting PCU "
               "(green -> red). Drag to rotate, hover for values.")
