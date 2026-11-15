"""OptiFlow ITS - Traffic Operations Command Center.

Enterprise Information Architecture & Visual Hierarchy:
1. Executive Header & Real-Time Subsystem Health Chips
2. Tier 1: Domain-Grouped Executive Telemetry Strip (Perception, Actuation, Optimization, Coordination)
3. Tier 2: Municipal Operations Launchpad (7 Studios Grouped into Dual Operational Decks)
4. Tier 3: Arterial Corridor Digital Twin Viewport (Studio 7 Interactive Progression Preview)
5. Tier 4: Subsystem Engineering & Empirical Validation Deck (Domain Inspection Tabs)
6. Municipal Advisory Notice: Certified regulatory engineering disclaimer
"""

from __future__ import annotations

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

import streamlit as st
import streamlit.components.v1 as components

from app.components.cards import show_disclaimer
from app.components.state import init_state
from app.components.theme import apply_theme, render_header, render_kpi_grid, sanitize_html
from app.utils import demo_video_path, list_annotated_videos
from src import config
from src.decision.intersection import load_intersection

st.set_page_config(
    page_title="OptiFlow ITS · Command Center",
    page_icon="🚦",
    layout="wide",
)

init_state()
apply_theme()

# Sidebar: Global Model Configuration & Studio Directory
with st.sidebar:
    st.markdown("### OptiFlow ITS")
    st.caption("Autonomous Traffic Management System")
    st.divider()

    st.subheader("System Configuration")
    weights_options = {
        "Fine-tuned (7 classes)": config.BEST_WEIGHTS,
        "COCO baseline (4 classes)": config.COCO_WEIGHTS,
    }
    available = {k: v for k, v in weights_options.items() if v.exists()}
    if available:
        label = st.radio("Detector Weights", list(available.keys()), index=0)
        st.session_state["detector_weights"] = str(available[label])
    else:
        st.error("No detector weights found.")

    st.divider()
    st.markdown("##### Operational Studios")
    st.caption("1 · Intersection Analysis & Violations")
    st.caption("2 · Signal Timing Plan & Optimization")
    st.caption("3 · Perception Models & Metrics")
    st.caption("4 · Deep RL Signal Control")
    st.caption("5 · NEMA TS 2 Dual-Ring 8-Phase")
    st.caption("6 · Live CCTV & RTSP Ingestion")
    st.caption("7 · Arterial Corridor Coordination")
    st.divider()
    st.caption("Hardware Mode: Edge CPU Inference")
    st.caption("Engine: OptiFlow Core v2.4")

# ==============================================================================
# 1. EXECUTIVE COMMAND HEADER & REAL-TIME SYSTEM STATUS
# ==============================================================================
best_exists = config.BEST_WEIGHTS.exists()
status_chips = [
    ("DETECTOR: 7-CLASS FINE-TUNED" if best_exists else "DETECTOR: COCO BASELINE", "chip-green"),
    ("ACTUATOR: CLOSED-LOOP NEMA TS 2", "chip-blue"),
    ("CALIBRATION: IPM 4-POINT HOMOGRAPHY", "chip-amber"),
    ("COORDINATION: 3-JUNCTION GREEN WAVE", "chip-green"),
]

render_header(
    title="OptiFlow ITS · Traffic Operations Command Center",
    subtitle="Autonomous Microscopic Traffic Signal Optimization, Edge-Native Computer Vision, & NEMA TS 2 Dual-Ring Arterial Coordination",
    chips=status_chips,
)

# ==============================================================================
# 2. TIER 1: DOMAIN-GROUPED EXECUTIVE TELEMETRY STRIP
# ==============================================================================
render_kpi_grid([
    {
        "domain": "Perception Domain",
        "label": "Vehicle Detection",
        "value": f"{len(config.TARGET_CLASS_NAMES)} Classes",
        "delta": "0.944 mAP@0.5 Val (+21.7% vs COCO)",
        "delta_positive": True,
        "help": "IRC:106 heterogeneous vehicle classes: Car, Bike, Bus, Rickshaw, Truck, Van, Tractor",
    },
    {
        "domain": "Actuation Domain",
        "label": "Clearance Cycle",
        "value": "1.0 s Loop",
        "delta": "NEMA TS 2 Dual-Ring Interlock",
        "delta_positive": True,
        "help": "Deterministic 1Hz dual-ring state machine clearance and gap-out cycle",
    },
    {
        "domain": "Optimization Domain",
        "label": "Control Regimes",
        "value": "3 Active Modes",
        "delta": "Webster + Capacity + Gating",
        "delta_positive": True,
        "help": "Regime 1: Webster delay minimization, Regime 2: Capacity stretch, Regime 3: Spillback gating",
    },
    {
        "domain": "Coordination Domain",
        "label": "Corridor Green Wave",
        "value": "850 m Span",
        "delta": "3 Synchronized Intersections",
        "delta_positive": True,
        "help": "Robertson dispersion progression across North Gate, Central Plaza, and South Boulevard",
    },
])

st.divider()

# ==============================================================================
# 3. TIER 2: MUNICIPAL OPERATIONS LAUNCHPAD (GROUPED BY WORKFLOW DOMAIN)
# ==============================================================================
st.subheader("Municipal Operations Consoles & Command Studios")
st.caption("Direct operator access to real-time analysis, adaptive timing, safety interlocks, and corridor coordination:")

deck_col1, deck_col2 = st.columns(2)

# ------------------------------------------------------------------------------
# DECK A: Perception, Surveillance & Field Enforcement
# ------------------------------------------------------------------------------
with deck_col1:
    st.markdown(sanitize_html("""
    <div style="background: #0d121f; border-left: 3px solid #2563eb; padding: 6px 12px; margin-bottom: 12px; border-radius: 0 6px 6px 0;">
        <span style="font-size: 0.75rem; font-weight: 700; color: #60a5fa; text-transform: uppercase; letter-spacing: 0.08em;">
            Deck A · Field Perception &amp; Surveillance
        </span>
    </div>
    """), unsafe_allow_html=True)

    # Studio 1
    st.markdown(sanitize_html("""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <span style="font-weight: 700; color: #ffffff; font-size: 0.95rem;">Studio 1 · Intersection Video Analysis</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: rgba(37, 99, 235, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.25); font-family: monospace;">EDGE CV</span>
        </div>
        <div style="font-size: 0.82rem; color: #94a3b8; line-height: 1.45; margin-bottom: 8px;">
            YOLOv8 7-class inference, kinematic stopped-queue tracking, stopped vs flowing velocity segregation, and automated red-light enforcement.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: #cbd5e1; font-family: monospace;">
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">0.944 mAP@0.5</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">ByteTrack</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">SQLite WAL</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 1: Intersection Analysis →", key="btn_launch_s1", type="primary", use_container_width=True):
        st.switch_page("pages/1_Intersection_Analysis.py")

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # Studio 3
    st.markdown(sanitize_html("""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <span style="font-weight: 700; color: #ffffff; font-size: 0.95rem;">Studio 3 · Perception Models &amp; Metrics</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: rgba(37, 99, 235, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.25); font-family: monospace;">EVALUATION</span>
        </div>
        <div style="font-size: 0.82rem; color: #94a3b8; line-height: 1.45; margin-bottom: 8px;">
            Rigorous precision-recall curves, confusion matrices, and empirical validation comparing the fine-tuned model against the baseline.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: #cbd5e1; font-family: monospace;">
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">805 Test Images</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">PR Curves</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">IRC:106 Standard</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 3: Model & Metrics →", key="btn_launch_s3", use_container_width=True):
        st.switch_page("pages/3_Model_and_Metrics.py")

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # Studio 6
    st.markdown(sanitize_html("""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <span style="font-weight: 700; color: #ffffff; font-size: 0.95rem;">Studio 6 · Live CCTV &amp; RTSP Ingestion</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: rgba(37, 99, 235, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.25); font-family: monospace;">LIVE SURVEILLANCE</span>
        </div>
        <div style="font-size: 0.82rem; color: #94a3b8; line-height: 1.45; margin-bottom: 8px;">
            Multi-camera RTSP network ingestion, adaptive sampling stride control, live HUD overlay feeds, and manual emergency preemption dispatch.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: #cbd5e1; font-family: monospace;">
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">RTSP / H.264</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">Multi-Camera</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">&lt;28ms Socket Latency</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 6: Live CCTV Studio →", key="btn_launch_s6", use_container_width=True):
        st.switch_page("pages/6_Live_CCTV_Studio.py")

# ------------------------------------------------------------------------------
# DECK B: Adaptive Control & Corridor Coordination
# ------------------------------------------------------------------------------
with deck_col2:
    st.markdown(sanitize_html("""
    <div style="background: #0d121f; border-left: 3px solid #10b981; padding: 6px 12px; margin-bottom: 12px; border-radius: 0 6px 6px 0;">
        <span style="font-size: 0.75rem; font-weight: 700; color: #34d399; text-transform: uppercase; letter-spacing: 0.08em;">
            Deck B · Adaptive Control &amp; Corridor Coordination
        </span>
    </div>
    """), unsafe_allow_html=True)

    # Studio 2
    st.markdown(sanitize_html("""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <span style="font-weight: 700; color: #ffffff; font-size: 0.95rem;">Studio 2 · Signal Timing Plan &amp; Optimization</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(52, 211, 153, 0.25); font-family: monospace;">OPTIMIZATION</span>
        </div>
        <div style="font-size: 0.82rem; color: #94a3b8; line-height: 1.45; margin-bottom: 8px;">
            Webster delay minimization formula, dynamic cycle length calculation, green split balancing, and 14-page certified thesis export.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: #cbd5e1; font-family: monospace;">
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">Webster Formulation</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">HCM 2010</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">14-Page PDF Thesis</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 2: Signal Timing Plan →", key="btn_launch_s2", use_container_width=True):
        st.switch_page("pages/2_Signal_Plan.py")

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # Studio 4
    st.markdown(sanitize_html("""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <span style="font-weight: 700; color: #ffffff; font-size: 0.95rem;">Studio 4 · Deep RL Signal Control (Digital Twin)</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(52, 211, 153, 0.25); font-family: monospace;">AI REINFORCEMENT</span>
        </div>
        <div style="font-size: 0.82rem; color: #94a3b8; line-height: 1.45; margin-bottom: 8px;">
            Closed-loop SUMO co-simulation, PPO reinforcement learning policy playground, real-time reward tracking, and queue dissipation benchmarks.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: #cbd5e1; font-family: monospace;">
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">TraCI Co-Sim</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">PPO Policy</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">+57.6% Delay Reduction</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 4: RL Signal Control →", key="btn_launch_s4", use_container_width=True):
        st.switch_page("pages/4_RL_Signal_Control.py")

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # Studio 5
    st.markdown(sanitize_html("""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <span style="font-weight: 700; color: #ffffff; font-size: 0.95rem;">Studio 5 · NEMA TS 2 Dual-Ring 8-Phase Studio</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(52, 211, 153, 0.25); font-family: monospace;">SAFETY INTERLOCK</span>
        </div>
        <div style="font-size: 0.82rem; color: #94a3b8; line-height: 1.45; margin-bottom: 8px;">
            Dual-ring 8-phase state machine with 4-barrier interlocks, deterministic yellow change + red clearance, and NEMA fail-safe watchdog.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: #cbd5e1; font-family: monospace;">
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">NEMA TS 2</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">4 Barriers</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">Fail-Safe Red Lock</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 5: NEMA 8-Phase Studio →", key="btn_launch_s5", use_container_width=True):
        st.switch_page("pages/5_NEMA_8Phase_Studio.py")

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # Studio 7
    st.markdown(sanitize_html("""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <span style="font-weight: 700; color: #ffffff; font-size: 0.95rem;">Studio 7 · Arterial Corridor Coordination Studio</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(52, 211, 153, 0.25); font-family: monospace;">ARTERIAL NET</span>
        </div>
        <div style="font-size: 0.82rem; color: #94a3b8; line-height: 1.45; margin-bottom: 8px;">
            Robertson platoon dispersion co-simulation, Time-Space Diagram (TSD), green wave progression, and queue-clearing offsets across 3 nodes.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: #cbd5e1; font-family: monospace;">
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">Robertson F=0.447</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">Time-Space CAD</span>
            <span style="background: #182032; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.06);">78.4% Stops Avoided</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 7: Corridor Coordination Studio →", key="btn_launch_s7", use_container_width=True):
        st.switch_page("pages/7_Corridor_Coordination.py")

st.divider()

# ==============================================================================
# 4. TIER 3: PRIMARY OPERATIONAL CENTERPIECE: ARTERIAL DIGITAL TWIN
# ==============================================================================
st.subheader("Arterial Corridor Operations · 850m Digital Twin")
st.caption("Studio 7 Live Dynamic Preview: Microscopic co-simulation of Robertson's platoon dispersion, dynamic queue offset flushing, and NEMA TS 2 actuation across 3 coordinated junctions:")

proto_static = config.ROOT / "app" / "static" / "prototype_apple_sleek.html"
if proto_static.exists():
    proto_html = proto_static.read_text(encoding="utf-8")
    components.html(proto_html, height=580, scrolling=False)
else:
    st.info("Interactive arterial simulation module ready.")

st.divider()

# ==============================================================================
# 5. TIER 4: SUBSYSTEM TECHNICAL DEEP-DIVE (DOMAIN-GROUPED INSPECTION TABS)
# ==============================================================================
st.subheader("Subsystem Technical Architecture & Empirical Validation")
st.caption("Explore underlying component configurations, geometric routing schemes, pipeline data flows, and validated SUMO micro-simulation benchmarks:")

tab_vision, tab_topo, tab_arch, tab_benchmarks = st.tabs([
    "Computer Vision & Edge Perception (Perception Engine)",
    "Network Topologies & Lane Routing (Geometric Engine)",
    "System Architecture & Pipeline (End-to-End Flow)",
    "Micro-Simulation Benchmarks (SUMO Validation)",
])

# ------------------------------------------------------------------------------
# TAB 1: Computer Vision & Edge Perception
# ------------------------------------------------------------------------------
with tab_vision:
    col_v1, col_v2 = st.columns([1.2, 1])

    with col_v1:
        st.markdown("##### Inspection Video Demonstration & Live HUD Overlay")
        annotated = list_annotated_videos()
        video_loaded = False
        if annotated:
            chosen = annotated[0]
            if chosen.exists():
                st.video(str(chosen))
                st.caption(f"Inspection stream: `{chosen.name}` (1920×1080 30FPS) with live 3-aspect signal lights and kinematic decision overlay.")
                video_loaded = True

        if not video_loaded:
            demo = demo_video_path()
            if demo is not None and demo.exists():
                st.video(str(demo))
                st.caption("Benchmark demonstration clip with real-time HUD telemetry overlay.")
                video_loaded = True

        if not video_loaded:
            st.info("No recorded inspection clip found. Launch **Studio 1: Intersection Analysis** to run live detection.")

    with col_v2:
        st.markdown("##### Perception Subsystem Specifications")
        st.markdown(
            sanitize_html("""
            <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 18px; line-height: 1.6; font-size: 0.88rem;">
                <div style="font-weight: 700; color: #ffffff; margin-bottom: 8px; border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 6px;">
                    Perception &amp; Tracking Architecture
                </div>
                <b>1. Detection Backbone:</b><br/>
                • Fine-tuned YOLOv8n (805-image annotated validation split)<br/>
                • Detection Accuracy: <b style="color: #10b981;">0.944 mAP@0.5</b> (+0.217 vs COCO baseline)<br/>
                • 7 IRC:106 vehicle classes: Car, Motorcycle, Bus, Autorickshaw, Truck, Van, Tractor<br/><br/>
                <b>2. Kinematics &amp; Tracking:</b><br/>
                • ByteTrack with Kalman motion prediction &amp; IoU matching<br/>
                • True halted queues (&lt;5 km/h) separated from flowing traffic<br/><br/>
                <b>3. Metric Homography &amp; Calibrations:</b><br/>
                • 4-point homography Inverse Perspective Mapping (IPM) computing physical distance in meters ($m$)<br/>
                • Dynamic headway calibrator: $s = 3600 / h$
            </div>
            """),
            unsafe_allow_html=True,
        )

# ------------------------------------------------------------------------------
# TAB 2: Network Topologies & Lane Routing
# ------------------------------------------------------------------------------
with tab_topo:
    st.markdown("##### Pre-Configured Geometric Intersection Topologies")
    st.caption("Inspect geometric routing schemes, saturation flow rates, and stage assignments across typical municipal road designs:")

    topologies = {
        "Two-Way Parallel Corridor": ("twoway_corridor.json", "Parallel arterial with concurrent green phases. Unequal volumes never stop opposing lanes."),
        "3-Way T-Junction": ("t_junction.json", "High-priority main highway with demand-actuated side-street green intervals."),
        "Single Road Corridor": ("single_road.json", "Continuous one-way corridor monitoring flow density with zero cross-street stops."),
        "4-Way Crossroad": ("fourway_crossroad.json", "Balanced 4-approach junction with cross-traffic conflict matrices and left-turn protection."),
    }

    topo_choice = st.selectbox("Active Geometry Preset", list(topologies.keys()), index=0)
    cfg_file, desc = topologies[topo_choice]
    cfg_path = config.ROOT / "configs" / "intersections" / cfg_file

    if cfg_path.exists():
        inter_data = load_intersection(cfg_path)
        c_left, c_right = st.columns([1, 2])
        with c_left:
            st.markdown(sanitize_html(f"""
            <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 18px; margin-bottom: 12px;">
                <div style="font-weight: 700; color: #ffffff; margin-bottom: 6px;">Operational Logic:</div>
                <div style="font-size: 0.88rem; color: #94a3b8; line-height: 1.5; margin-bottom: 14px;">{desc}</div>
                <div style="display: flex; gap: 12px;">
                    <div style="background: #182032; padding: 8px 12px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.08); flex: 1;">
                        <div style="font-size: 0.7rem; color: #94a3b8; text-transform: uppercase;">Lost Time</div>
                        <div style="font-size: 1.15rem; font-weight: 700; color: #fff;">{inter_data.total_lost_time:.0f}s / cycle</div>
                    </div>
                    <div style="background: #182032; padding: 8px 12px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.08); flex: 1;">
                        <div style="font-size: 0.7rem; color: #94a3b8; text-transform: uppercase;">Phases</div>
                        <div style="font-size: 1.15rem; font-weight: 700; color: #60a5fa;">{len(inter_data.phases)} Schemes</div>
                    </div>
                </div>
            </div>
            """), unsafe_allow_html=True)
        with c_right:
            lane_badges = []
            for p in inter_data.phases:
                app = inter_data.approaches.get(p.approach)
                label = app.label if app else p.approach
                lanes = app.lanes if app else 1
                lane_badges.append(f"- **Phase {p.id}** ({label}): `{lanes} lane(s)` · Saturation Flow: `{lanes * config.SATURATION_FLOW:.0f} PCU/h`")
            st.markdown("**Phase & Approach Allocation:**\n" + "\n".join(lane_badges))

# ------------------------------------------------------------------------------
# TAB 3: System Architecture & Pipeline
# ------------------------------------------------------------------------------
with tab_arch:
    st.markdown(
        """
        ```mermaid
        flowchart LR
            V[Intersection Video] --> Y[YOLOv8 + ByteTrack]
            Y --> K[Velocity Decomposition: Stopped vs Flowing]
            K --> I[IPM 4-Point Homography: Distance in Meters]
            I --> D[Dynamic Saturation Calibrator: s = 3600 / h]
            D --> DR[Dual-Regime Engine: Webster vs Anti-Spillback Gating]
            DR --> ACT[Adaptive Actuator: Gap-Out & Dilemma Zone]
            ACT --> HUD[Live Video HUD & Signal Aspects]
        ```
        """
    )
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(
            r"""
            **Analysis & Perception Layer:**
            - **Fine-tuned YOLOv8n:** 7 classes aligned to IRC:106 mixed traffic.
            - **Velocity Decomposition:** Identifies true halted queues (< 5 km/h) vs flowing traffic.
            - **IPM Homography:** Computes physical distance backwards from stopline in **meters ($m$)**.
            """
        )
    with col_b:
        st.markdown(
            r"""
            **Decision & Control Layer:**
            - **Dual-Regime Engine:** Switches from Webster delay minimization to Gating at $Y \ge 0.95$.
            - **Closed-Loop Actuation:** Second-by-second Gap-Out, Max-Out, Dilemma Zone protection.
            - **Dynamic Headway Tracking:** Calibrates real site saturation flow from observed vehicle departures.
            """
        )

# ------------------------------------------------------------------------------
# TAB 4: Micro-Simulation Benchmarks
# ------------------------------------------------------------------------------
with tab_benchmarks:
    st.markdown("**Validated Controller Comparison (SUMO Micro-Simulation):**")
    bench_data = [
        {"Controller Type": "Fixed-Time Baseline", "Normal Traffic Delay": "658.5 s/veh", "Stress Traffic Delay": "472.8 s/veh", "Efficiency Gain": "Baseline (0%)"},
        {"Controller Type": "Rule-Based Dynamic Actuation", "Normal Traffic Delay": "335.6 s/veh", "Stress Traffic Delay": "107.8 s/veh", "Efficiency Gain": "+49.0% Delay Reduction"},
        {"Controller Type": "PPO Reinforcement Learning", "Normal Traffic Delay": "279.0 s/veh", "Stress Traffic Delay": "97.6 s/veh", "Efficiency Gain": "+57.6% (Peak: +79.4%)"},
    ]
    st.dataframe(bench_data, width="stretch", hide_index=True)
    st.caption("Simulated under identical random seeds and volume demands in SUMO micro-simulation environment.")

st.divider()

# ==============================================================================
# 6. MUNICIPAL ADVISORY FOOTER
# ==============================================================================
show_disclaimer()
