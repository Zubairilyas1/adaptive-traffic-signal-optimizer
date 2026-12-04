"""Page 6 - Live RTSP / IP Camera Ingestion & NEMA TS2 Actuator Studio."""

from __future__ import annotations

import time
from typing import Optional

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

import pandas as pd
import streamlit as st

from app.components.state import init_state
from app.components.theme import (
    apply_theme,
    get_theme_tokens,
    is_dark_mode,
    render_breadcrumb,
    render_header,
    render_kpi_grid,
    sanitize_html,
)
from src.decision.fail_safe import HealthState
from src.inference.live_cctv_worker import (
    LiveCCTVWorker,
    LiveCCTVWorkerConfig,
)
from src.inference.rtsp_stream import (
    StreamSourceConfig,
    StreamSourceType,
)

NEMA_MOVEMENT_NAMES: dict[int, str] = {
    1: "Phase 1: SB Left Turn",
    2: "Phase 2: NB Through / Right",
    3: "Phase 3: WB Left Turn",
    4: "Phase 4: EB Through / Right",
    5: "Phase 5: NB Left Turn",
    6: "Phase 6: SB Through / Right",
    7: "Phase 7: EB Left Turn",
    8: "Phase 8: WB Through / Right",
}

NEMA_SHORT_NAMES: dict[int, str] = {
    1: "P1 (SB Left)",
    2: "P2 (NB Thru)",
    3: "P3 (WB Left)",
    4: "P4 (EB Thru)",
    5: "P5 (NB Left)",
    6: "P6 (SB Thru)",
    7: "P7 (EB Left)",
    8: "P8 (WB Thru)",
}


def _generate_standby_frame():
    import cv2
    import numpy as np
    img = np.zeros((720, 1280, 3), dtype=np.uint8)
    img[:] = (10, 15, 29)  # dark slate #0a0f1d (RGB; st.image expects RGB)
    cv2.circle(img, (640, 360), 140, (30, 45, 60), 2)
    cv2.circle(img, (640, 360), 70, (30, 45, 60), 1)
    cv2.line(img, (640, 180), (640, 540), (30, 45, 60), 1)
    cv2.line(img, (460, 360), (820, 360), (30, 45, 60), 1)
    cv2.putText(img, "OPTIFLOW LIVE CCTV VIEWPORT - STANDBY", (340, 340), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 240, 255), 2)
    cv2.putText(img, "Select camera source and click 'Start Stream' to ingest", (370, 385), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (148, 163, 184), 1)
    return img  # colour values above are already RGB (the BGR->RGB flip turned cyan into yellow)

init_state()
apply_theme()

render_breadcrumb("OPERATIONS > LIVE CCTV & RTSP STREAM STUDIO")
render_header(
    title="Live CCTV / RTSP Stream Ingestion & Dual-Ring Actuator",
    subtitle="Zero-latency frame-dropping circular buffer connected to YOLOv8 tracking and NEMA TS2 Dual-Ring AI actuation.",
    badge_label="LIVE RTSP INGESTION",
    badge_color="blue",
)

# ---------------------------------------------------------------------------
# Sidebar: Stream Source Configuration
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Camera Ingestion Settings")

    source_choice = st.radio(
        "Camera Source",
        options=[
            "Mock Intersection CCTV (Multi-Quadrant Simulation)",
            "Local USB / Webcam (Device 0)",
            "Custom Network RTSP / IP Camera",
        ],
        index=0,
    )

    rtsp_url = ""
    if source_choice == "Custom Network RTSP / IP Camera":
        rtsp_url = st.text_input(
            "RTSP Stream URL",
            value="rtsp://192.168.1.100:554/live",
            help="Enter a valid rtsp:// or http:// video stream URI.",
        )

    target_fps = st.slider("Target Ingestion FPS", min_value=10, max_value=30, value=20, step=5)
    policy_mode = st.selectbox("AI Actuation Policy", options=["max_pressure", "fixed", "ppo"], index=0)

    st.markdown("---")

    # stacked: two buttons side by side in the sidebar truncated the labels ("Start Stre...")
    start_btn = st.button("Start Stream", width="stretch", type="primary", icon=":material/play_arrow:")
    stop_btn = st.button("Stop Stream", width="stretch", icon=":material/stop:")

# ---------------------------------------------------------------------------
# Session State Lifecycle Management
# ---------------------------------------------------------------------------
if "cctv_worker" not in st.session_state:
    st.session_state["cctv_worker"] = None

# Handle Stop
if stop_btn and st.session_state["cctv_worker"] is not None:
    st.session_state["cctv_worker"].stop()
    st.session_state["cctv_worker"] = None
    st.toast("CCTV Ingestion Stream stopped.")
    st.rerun()

# Handle Start
if start_btn:
    if st.session_state["cctv_worker"] is not None:
        st.session_state["cctv_worker"].stop()
        st.session_state["cctv_worker"] = None

    if source_choice.startswith("Mock"):
        src_type = StreamSourceType.MOCK
        uri = "mock://intersection_quadrant_cctv"
        cam_idx = 0
    elif source_choice.startswith("Local"):
        src_type = StreamSourceType.WEBCAM
        uri = "0"
        cam_idx = 0
    else:
        src_type = StreamSourceType.RTSP
        uri = rtsp_url.strip()
        cam_idx = 0

    stream_cfg = StreamSourceConfig(
        source_type=src_type,
        uri=uri,
        webcam_index=cam_idx,
        target_fps=float(target_fps),
        frame_width=1280,
        frame_height=720,
    )

    worker_cfg = LiveCCTVWorkerConfig(
        stream_config=stream_cfg,
        use_detector=True,
        policy_mode=policy_mode,
        hud_overlay=True,
        target_fps=float(target_fps),
        fail_safe_timeout_s=3.0,
    )

    worker = LiveCCTVWorker(worker_cfg)
    worker.start()
    st.session_state["cctv_worker"] = worker
    st.toast(f"Started ingestion from: {uri}")
    time.sleep(0.3)
    st.rerun()

worker: Optional[LiveCCTVWorker] = st.session_state["cctv_worker"]
is_streaming = worker is not None and worker._running

# ---------------------------------------------------------------------------
# Top Executive Stream Telemetry Bar (Responsive Auto-Fit Grid)
# ---------------------------------------------------------------------------
@st.fragment(run_every=1.0)
def _live_kpis(worker) -> None:
    """Stream KPIs, refreshed with the viewport (they used to freeze at the Start click)."""
    telem = worker.get_telemetry()
    healthy = telem.health_state == HealthState.NORMAL
    render_kpi_grid([
        {
            "label": "Capture FPS",
            "value": f"{telem.stream_telemetry.capture_fps:.1f} FPS",
            "delta": "Measured capture rate",
            "delta_positive": telem.stream_telemetry.capture_fps > 0,
            "icon": None,
        },
        {
            "label": "Frame Latency",
            "value": f"{telem.stream_telemetry.frame_latency_ms:.1f} ms",
            "delta": "Measured: frame read -> processed",
            "delta_positive": telem.stream_telemetry.frame_latency_ms < 100.0,
            "icon": None,
        },
        {
            "label": "Buffer Drop Rate",
            "value": f"{telem.stream_telemetry.drop_rate_pct:.1f}%",
            "delta": f"{telem.stream_telemetry.total_dropped_frames} Frames Dropped",
            "delta_positive": telem.stream_telemetry.drop_rate_pct < 5.0,
            "icon": None,
        },
        {
            "label": "Inference FPS",
            "value": f"{telem.fps_inference:.1f} FPS",
            "delta": f"{telem.active_vehicles_count} Vehicles Tracked",
            "delta_positive": True,
            "icon": None,
        },
        {
            "label": "Watchdog Health",
            "value": "Healthy" if healthy else "Fail-Safe",
            "delta": "Live AI control" if healthy else "Fixed-time fallback active",
            "delta_positive": healthy,
            "icon": None,
        },
    ])


if is_streaming and worker is not None:
    _live_kpis(worker)
else:
    render_kpi_grid([
        {"label": "Capture FPS", "value": "-", "delta": "Standby Mode", "delta_positive": True, "icon": None},
        {"label": "Frame Latency", "value": "-", "delta": "Not streaming", "delta_positive": True, "icon": None},
        {"label": "Buffer Drop Rate", "value": "0.0%", "delta": "Queue Ready (maxsize=1)", "delta_positive": True, "icon": None},
        {"label": "Inference FPS", "value": "-", "delta": "YOLOv8 + ByteTrack", "delta_positive": True, "icon": None},
        {"label": "Watchdog Health", "value": "Standby", "delta": "Ready to Ingest", "delta_positive": True, "icon": None},
    ])

st.markdown("---")

# ---------------------------------------------------------------------------
# Main Tabs: 1. Live Viewport | 2. Emergency Preemption | 3. Telemetry & Queues
# ---------------------------------------------------------------------------
tab_view, tab_preempt, tab_charts = st.tabs([
    "Live Viewport & NEMA HUD",
    "Emergency Vehicle Preemption Dispatcher",
    "8-Phase Telemetry & Metric Queues",
])

# ---------------------------------------------------------------------------
# TAB 1: Live Viewport & NEMA HUD
# ---------------------------------------------------------------------------
@st.fragment(run_every=0.5)
def _live_viewport(worker) -> None:
    """Live frame + ring status, refreshed every 0.5 s without rerunning the page
    (it used to need a manual "Poll / Refresh" click)."""
    has_frame, frame_bgr, ts = worker.get_latest_frame()
    telem = worker.get_telemetry()

    if has_frame and frame_bgr is not None:
        # Convert BGR to RGB for Streamlit display
        frame_rgb = frame_bgr[:, :, ::-1]
        st.image(frame_rgb, caption=f"Live Feed: {telem.source_uri} | Capture TS: {ts:.3f}", width="stretch")
    else:
        st.warning("Connecting to camera stream... waiting for frames.")

    # Dual-Ring Live Status Badges
    c_r1, c_r2, c_bar = st.columns([4, 4, 3])
    t_cctv = get_theme_tokens()

    with c_r1:
        p1_name = NEMA_MOVEMENT_NAMES.get(telem.ring1_phase, f"Phase {telem.ring1_phase}")
        st.markdown(sanitize_html(f"""
        <div style="background: {t_cctv['card_bg']}; border: {t_cctv['card_border']}; border-radius: 10px; padding: 14px; box-shadow: {t_cctv['card_shadow']};">
            <div style="font-weight: 700; color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'};">RING 1: {p1_name}</div>
            <div style="font-size: 1.1rem; margin-top: 4px; color: {t_cctv['title_color']};">
                Status: <b>{telem.ring1_interval}</b> ({telem.ring1_elapsed_s:.1f}s elapsed)
            </div>
        </div>
        """), unsafe_allow_html=True)

    with c_r2:
        p2_name = NEMA_MOVEMENT_NAMES.get(telem.ring2_phase, f"Phase {telem.ring2_phase}")
        st.markdown(sanitize_html(f"""
        <div style="background: {t_cctv['card_bg']}; border: {t_cctv['card_border']}; border-radius: 10px; padding: 14px; box-shadow: {t_cctv['card_shadow']};">
            <div style="font-weight: 700; color: {'#34d399' if is_dark_mode() else '#047857'};">RING 2: {p2_name}</div>
            <div style="font-size: 1.1rem; margin-top: 4px; color: {t_cctv['title_color']};">
                Status: <b>{telem.ring2_interval}</b> ({telem.ring2_elapsed_s:.1f}s elapsed)
            </div>
        </div>
        """), unsafe_allow_html=True)

    with c_bar:
        st.markdown(sanitize_html(f"""
        <div style="background: {t_cctv['card_bg']}; border: {t_cctv['card_border']}; border-radius: 10px; padding: 14px; box-shadow: {t_cctv['card_shadow']};">
            <div style="font-weight: 700; color: {t_cctv['text_muted']};">BARRIER & TLS MATRIX</div>
            <div style="font-size: 0.95rem; margin-top: 4px; color: {t_cctv['title_color']};">
                Stage: <b>{telem.current_stage}</b><br>
                SUMO TLS: <code style="color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'}; background: {t_cctv['subtle_bg']}; padding: 1px 4px; border-radius: 4px;">{telem.tls_state_12}</code>
            </div>
        </div>
        """), unsafe_allow_html=True)



with tab_view:
    if not is_streaming or worker is None:
        st.info("Select a camera source from the sidebar and click **Start Stream** to begin live ingestion.")
        st.image(
            _generate_standby_frame(),
            caption="CCTV Viewport Standby (Ready for Live Stream)",
            width="stretch",
        )
    else:
        _live_viewport(worker)

# ---------------------------------------------------------------------------
# TAB 2: Emergency Preemption Dispatcher
# ---------------------------------------------------------------------------
with tab_preempt:
    st.markdown("### High-Priority Emergency Vehicle Preemption")
    st.caption("Immediately forces crossing traffic through yellow/all-red clearance intervals and opens an exclusive green wave corridor.")

    if is_streaming and worker is not None:
        telem = worker.get_telemetry()
        if telem.active_preemption:
            preempt_phase_name = NEMA_MOVEMENT_NAMES.get(telem.active_preemption, f"Phase {telem.active_preemption}")
            st.error(f"EMERGENCY PREEMPTION IN PROGRESS: Priority Green Wave granted for **{preempt_phase_name}**!")
            if st.button("Clear Emergency Preemption Wave", type="primary", width="stretch"):
                worker.clear_preemption()
                st.toast("Emergency preemption cleared.")
                time.sleep(0.2)
                st.rerun()
        else:
            st.success("Preemption System Standby: All 8 approaches operating under normal adaptive dual-ring control.")

        st.markdown("#### Dispatch Emergency Wave by Movement Approach:")
        row1_cols = st.columns(4)
        row2_cols = st.columns(4)

        # Phases 1..4 (Row 1)
        for i, phase_id in enumerate([1, 2, 3, 4]):
            p_name = NEMA_SHORT_NAMES.get(phase_id, f"Phase {phase_id}")
            if row1_cols[i].button(f"Dispatch {p_name}", key=f"preempt_{phase_id}", width="stretch"):
                worker.request_preemption(phase_id)
                st.toast(f"Dispatched Emergency Preemption on Phase {phase_id}!")
                time.sleep(0.2)
                st.rerun()

        # Phases 5..8 (Row 2)
        for i, phase_id in enumerate([5, 6, 7, 8]):
            p_name = NEMA_SHORT_NAMES.get(phase_id, f"Phase {phase_id}")
            if row2_cols[i].button(f"Dispatch {p_name}", key=f"preempt_{phase_id}", width="stretch"):
                worker.request_preemption(phase_id)
                st.toast(f"Dispatched Emergency Preemption on Phase {phase_id}!")
                time.sleep(0.2)
                st.rerun()
    else:
        st.info("Start camera ingestion stream to enable the live emergency preemption dispatcher.")

# ---------------------------------------------------------------------------
# TAB 3: Real-Time Telemetry & Metric Queues
# ---------------------------------------------------------------------------
with tab_charts:
    st.markdown("### 8-Phase Metric Queues & PCU Demand Pressure")

    if is_streaming and worker is not None:
        telem = worker.get_telemetry()

        # Build Dataframe for 8 movements
        chart_data = []
        for pid in range(1, 9):
            chart_data.append({
                "Phase": f"Φ{pid} {NEMA_SHORT_NAMES.get(pid, '')}",
                "Queue (m)": telem.queues_m.get(pid, 0.0),
                "PCU Demand": telem.pcu_counts.get(pid, 0.0),
            })
        df_metrics = pd.DataFrame(chart_data)

        c_q, c_pcu = st.columns(2)
        with c_q:
            st.markdown("#### Metric Queue Length ($m$) per Movement")
            st.bar_chart(df_metrics.set_index("Phase")["Queue (m)"], color="#ef4444")

        with c_pcu:
            st.markdown("#### PCU Vehicular Demand per Movement")
            st.bar_chart(df_metrics.set_index("Phase")["PCU Demand"], color="#2563eb")

        st.markdown("#### Live RL Decision Rationale")
        st.markdown(sanitize_html(f"""
        <div style="background: {'#111827' if is_dark_mode() else '#eff6ff'}; border-left: 4px solid #2563eb; border-radius: 6px; padding: 14px; box-shadow: 0 1px 2px rgba(0,0,0,0.03);">
            <div style="font-weight: 700; color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'}; font-size: 1.05rem;">
                Action: {telem.latest_action_name} | Step Reward: {telem.latest_reward:+.3f}
            </div>
            <div style="color: {'#cbd5e1' if is_dark_mode() else '#334155'}; margin-top: 6px; font-size: 0.95rem;">
                Rationale: <i>{telem.latest_rationale}</i>
            </div>
        </div>
        """), unsafe_allow_html=True)
    else:
        st.info("Start camera stream to view live queue depth distributions and RL rationale.")
