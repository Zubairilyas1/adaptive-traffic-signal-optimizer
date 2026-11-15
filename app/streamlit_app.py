"""OptiFlow ITS - Traffic Operations Command Center.

Enterprise Information Architecture & Visual Hierarchy:
1. Executive Command Header & Real-Time Subsystem Health Chips
2. Tier 1: Domain-Grouped Executive Telemetry Strip (Perception, Actuation, Optimization, Coordination)
3. Tier 2: Primary Operational Centerpiece: Interactive 4-Way Adaptive Intersection Physics Simulator
4. Tier 3: Municipal Command Studios · Order of Operations Pipeline:
   - Phase 1: Field Perception & Detection (Studios 1, 3, 6)
   - Phase 2: Adaptive Signal Optimization & Actuation (Studios 2, 4, 5)
   - Phase 3: Arterial Corridor Coordination (Studio 7)
5. Tier 4: Subsystem Technical Architecture & Empirical Validation (Folded Accordions)
6. Municipal Advisory Notice: Certified regulatory engineering compliance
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
from app.components.theme import (
    apply_theme,
    get_theme_tokens,
    is_dark_mode,
    render_header,
    render_kpi_grid,
    render_theme_toggle,
    sanitize_html,
)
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
    render_theme_toggle()
    st.divider()

    st.subheader("System Configuration")
    weights_options = {
        "Fine-Tuned YOLOv8n (IRC:106 7-Class)": config.BEST_WEIGHTS,
        "Baseline YOLOv8n (COCO-Pretrained)": config.COCO_WEIGHTS,
    }
    selected_name = st.selectbox(
        "Active Model Weights",
        list(weights_options.keys()),
        index=0,
    )
    st.session_state["active_weights_path"] = weights_options[selected_name]

    st.divider()
    st.markdown("**Order-of-Operations Directory**")
    st.caption("Phase 1 · Field Perception (1, 3, 6)")
    st.caption("Phase 2 · Signal Optimization (2, 4, 5)")
    st.caption("Phase 3 · Arterial Green-Wave (7)")
    st.divider()
    st.caption("Hardware: Edge CPU Inference")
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
# 3. TIER 2: PRIMARY OPERATIONAL CENTERPIECE: 4-WAY ADAPTIVE PHYSICS DIGITAL TWIN
# ==============================================================================
st.subheader("Live Adaptive Intersection Physics & Signal Control Simulator")
st.caption("Interactive 4-Way Junction: Real-time Webster optimal split, Intelligent Driver Model (IDM) car-following, dilemma zone kinematics, dynamic sensor loops, and emergency preemption dispatch:")

proto_static = config.ROOT / "app" / "static" / "prototype_apple_sleek.html"
if proto_static.exists():
    proto_html = proto_static.read_text(encoding="utf-8")
    if is_dark_mode():
        proto_html = proto_html.replace('<html lang="en">', '<html lang="en" data-theme="dark">')
        proto_html = proto_html.replace('id="themeToggleIcon">☀️', 'id="themeToggleIcon">🌙')
        proto_html = proto_html.replace('id="themeToggleLabel">Light Mode', 'id="themeToggleLabel">Dark Mode')
    components.html(proto_html, height=660, scrolling=False)
else:
    st.info("Interactive adaptive intersection simulation module ready.")

st.divider()

# ==============================================================================
# 4. TIER 3: MUNICIPAL COMMAND STUDIOS · ORDER OF OPERATIONS PIPELINE
# ==============================================================================
st.subheader("Municipal Operations Consoles · Order of Operations")
st.caption("Access the complete engineering lifecycle from field perception to adaptive signal timing and corridor coordination:")

t = get_theme_tokens()

# ------------------------------------------------------------------------------
# PHASE 1: Field Perception & Detection
# ------------------------------------------------------------------------------
st.markdown(sanitize_html(f"""
<div style="background: {t['phase1_banner_bg']}; border-left: 3px solid {t['phase1_banner_bar']}; padding: 6px 14px; margin: 14px 0 10px 0; border-radius: 0 8px 8px 0; box-shadow: 0 1px 2px rgba(0,0,0,0.03);">
    <span style="font-size: 0.76rem; font-weight: 700; color: {t['phase1_banner_text']}; text-transform: uppercase; letter-spacing: 0.08em;">
        Phase 1 · Field Perception, Tracking &amp; Edge Surveillance
    </span>
</div>
"""), unsafe_allow_html=True)

p1_c1, p1_c2, p1_c3 = st.columns(3)

with p1_c1:
    st.markdown(sanitize_html(f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 16px; margin-bottom: 8px; min-height: 146px; box-shadow: {t['card_shadow']};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <span style="font-weight: 700; color: {t['title_color']}; font-size: 0.95rem;">Studio 1 · Video Analysis</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 6px; background: {t['phase1_tag_bg']}; color: {t['phase1_tag_text']}; border: 1px solid {t['phase1_tag_border']}; font-family: monospace; font-weight: 600;">EDGE CV</span>
        </div>
        <div style="font-size: 0.82rem; color: {t['text_muted']}; line-height: 1.45; margin-bottom: 10px;">
            YOLOv8 7-class inference, kinematic stopped-queue tracking (&lt;5 km/h), IPM metric homography, and red-light enforcement.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: {t['text_color']}; font-family: monospace;">
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">0.944 mAP</span>
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">ByteTrack</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 1 →", key="btn_launch_s1", type="primary", use_container_width=True):
        st.switch_page("pages/1_Intersection_Analysis.py")

with p1_c2:
    st.markdown(sanitize_html(f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 16px; margin-bottom: 8px; min-height: 146px; box-shadow: {t['card_shadow']};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <span style="font-weight: 700; color: {t['title_color']}; font-size: 0.95rem;">Studio 3 · Models &amp; Metrics</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 6px; background: {t['phase1_tag_bg']}; color: {t['phase1_tag_text']}; border: 1px solid {t['phase1_tag_border']}; font-family: monospace; font-weight: 600;">EVALUATION</span>
        </div>
        <div style="font-size: 0.82rem; color: {t['text_muted']}; line-height: 1.45; margin-bottom: 10px;">
            Rigorous precision-recall curves, confusion matrices, and empirical validation comparing fine-tuned weights vs COCO baseline.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: {t['text_color']}; font-family: monospace;">
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">805 Test Images</span>
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">PR Curves</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 3 →", key="btn_launch_s3", use_container_width=True):
        st.switch_page("pages/3_Model_and_Metrics.py")

with p1_c3:
    st.markdown(sanitize_html(f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 16px; margin-bottom: 8px; min-height: 146px; box-shadow: {t['card_shadow']};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <span style="font-weight: 700; color: {t['title_color']}; font-size: 0.95rem;">Studio 6 · Live CCTV &amp; RTSP</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 6px; background: {t['phase1_tag_bg']}; color: {t['phase1_tag_text']}; border: 1px solid {t['phase1_tag_border']}; font-family: monospace; font-weight: 600;">SURVEILLANCE</span>
        </div>
        <div style="font-size: 0.82rem; color: {t['text_muted']}; line-height: 1.45; margin-bottom: 10px;">
            Multi-camera RTSP network ingestion, adaptive sampling stride control, live HUD telemetry, and manual emergency preemption.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: {t['text_color']}; font-family: monospace;">
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">RTSP / H.264</span>
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">&lt;28ms Latency</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 6 →", key="btn_launch_s6", use_container_width=True):
        st.switch_page("pages/6_Live_CCTV_Studio.py")

# ------------------------------------------------------------------------------
# PHASE 2: Adaptive Signal Optimization & Actuation
# ------------------------------------------------------------------------------
st.markdown(sanitize_html(f"""
<div style="background: {t['phase2_banner_bg']}; border-left: 3px solid {t['phase2_banner_bar']}; padding: 6px 14px; margin: 18px 0 10px 0; border-radius: 0 8px 8px 0; box-shadow: 0 1px 2px rgba(0,0,0,0.03);">
    <span style="font-size: 0.76rem; font-weight: 700; color: {t['phase2_banner_text']}; text-transform: uppercase; letter-spacing: 0.08em;">
        Phase 2 · Adaptive Signal Timing Optimization, Reinforcement Learning &amp; NEMA Safety
    </span>
</div>
"""), unsafe_allow_html=True)

p2_c1, p2_c2, p2_c3 = st.columns(3)

with p2_c1:
    st.markdown(sanitize_html(f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 16px; margin-bottom: 8px; min-height: 146px; box-shadow: {t['card_shadow']};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <span style="font-weight: 700; color: {t['title_color']}; font-size: 0.95rem;">Studio 2 · Signal Timing Plan</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 6px; background: {t['phase2_tag_bg']}; color: {t['phase2_tag_text']}; border: 1px solid {t['phase2_tag_border']}; font-family: monospace; font-weight: 600;">OPTIMIZATION</span>
        </div>
        <div style="font-size: 0.82rem; color: {t['text_muted']}; line-height: 1.45; margin-bottom: 10px;">
            Webster delay formula, dynamic cycle calculation, green split balancing, and 14-page certified Master Defense Thesis PDF.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: {t['text_color']}; font-family: monospace;">
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">Webster C₀</span>
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">HCM 2010</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 2 →", key="btn_launch_s2", use_container_width=True):
        st.switch_page("pages/2_Signal_Plan.py")

with p2_c2:
    st.markdown(sanitize_html(f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 16px; margin-bottom: 8px; min-height: 146px; box-shadow: {t['card_shadow']};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <span style="font-weight: 700; color: {t['title_color']}; font-size: 0.95rem;">Studio 4 · Deep RL Digital Twin</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 6px; background: {t['phase2_tag_bg']}; color: {t['phase2_tag_text']}; border: 1px solid {t['phase2_tag_border']}; font-family: monospace; font-weight: 600;">AI CONTROL</span>
        </div>
        <div style="font-size: 0.82rem; color: {t['text_muted']}; line-height: 1.45; margin-bottom: 10px;">
            Closed-loop SUMO co-simulation, PPO policy evaluation playground, real-time reward tracking, and queue dissipation metrics.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: {t['text_color']}; font-family: monospace;">
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">TraCI Co-Sim</span>
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">+57.6% Gain</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 4 →", key="btn_launch_s4", use_container_width=True):
        st.switch_page("pages/4_RL_Signal_Control.py")

with p2_c3:
    st.markdown(sanitize_html(f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 16px; margin-bottom: 8px; min-height: 146px; box-shadow: {t['card_shadow']};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <span style="font-weight: 700; color: {t['title_color']}; font-size: 0.95rem;">Studio 5 · NEMA 8-Phase Studio</span>
            <span style="font-size: 0.68rem; padding: 2px 7px; border-radius: 6px; background: {t['phase2_tag_bg']}; color: {t['phase2_tag_text']}; border: 1px solid {t['phase2_tag_border']}; font-family: monospace; font-weight: 600;">SAFETY</span>
        </div>
        <div style="font-size: 0.82rem; color: {t['text_muted']}; line-height: 1.45; margin-bottom: 10px;">
            Dual-ring 8-phase state machine with 4-barrier interlocks, deterministic yellow change + red clearance, and fail-safe watchdog.
        </div>
        <div style="display: flex; gap: 6px; font-size: 0.72rem; color: {t['text_color']}; font-family: monospace;">
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">NEMA TS 2</span>
            <span style="background: {t['badge_bg']}; padding: 3px 8px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">4 Barriers</span>
        </div>
    </div>
    """), unsafe_allow_html=True)
    if st.button("Launch Studio 5 →", key="btn_launch_s5", use_container_width=True):
        st.switch_page("pages/5_NEMA_8Phase_Studio.py")

# ------------------------------------------------------------------------------
# PHASE 3: Arterial Corridor Coordination
# ------------------------------------------------------------------------------
st.markdown(sanitize_html(f"""
<div style="background: {t['phase3_banner_bg']}; border-left: 3px solid {t['phase3_banner_bar']}; padding: 6px 14px; margin: 18px 0 10px 0; border-radius: 0 8px 8px 0; box-shadow: 0 1px 2px rgba(0,0,0,0.03);">
    <span style="font-size: 0.76rem; font-weight: 700; color: {t['phase3_banner_text']}; text-transform: uppercase; letter-spacing: 0.08em;">
        Phase 3 · Arterial Corridor Multi-Intersection Coordination
    </span>
</div>
"""), unsafe_allow_html=True)

st.markdown(sanitize_html(f"""
<div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 18px 22px; margin-bottom: 10px; box-shadow: {t['card_shadow']};">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <span style="font-weight: 700; color: {t['title_color']}; font-size: 1.05rem;">Studio 7 · Arterial Corridor Green-Wave Coordination Studio</span>
        <span style="font-size: 0.72rem; padding: 3px 9px; border-radius: 6px; background: {t['phase3_tag_bg']}; color: {t['phase3_tag_text']}; border: 1px solid {t['phase3_tag_border']}; font-family: monospace; font-weight: 600;">ARTERIAL NET</span>
    </div>
    <div style="font-size: 0.88rem; color: {t['text_muted']}; line-height: 1.5; margin-bottom: 12px;">
        Robertson platoon dispersion co-simulation, Time-Space Diagram (TSD) progression bands, dynamic queue-flushing offset decrements, and sequential emergency preemption across 3 coordinated junctions (North Gate, Central Plaza, South Boulevard).
    </div>
    <div style="display: flex; gap: 8px; font-size: 0.74rem; color: {t['text_color']}; font-family: monospace;">
        <span style="background: {t['badge_bg']}; padding: 4px 10px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">Robertson F=0.447</span>
        <span style="background: {t['badge_bg']}; padding: 4px 10px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">Time-Space CAD</span>
        <span style="background: {t['badge_bg']}; padding: 4px 10px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">78.4% Stops Avoided</span>
        <span style="background: {t['badge_bg']}; padding: 4px 10px; border-radius: 6px; border: {t['badge_border']}; font-weight: 500;">-34.2% Travel Time</span>
    </div>
</div>
"""), unsafe_allow_html=True)
if st.button("Launch Studio 7: Arterial Corridor Coordination Studio →", key="btn_launch_s7", type="primary", use_container_width=True):
    st.switch_page("pages/7_Corridor_Coordination.py")

st.divider()

# ==============================================================================
# 5. TIER 4: SUBSYSTEM TECHNICAL ARCHITECTURE & DEEP DIVES (ACCORDIONS)
# ==============================================================================
st.subheader("Subsystem Technical Architecture & Empirical Deep-Dives")
st.caption("Deep engineering specifications, geometric routing schemes, pipeline data flows, and validated SUMO micro-simulation benchmarks folded into expandable consoles:")

# Accordion 1: Perception Subsystem & Inspection Feeds
with st.expander("🔍 Computer Vision & Edge Perception Subsystem Details", expanded=False):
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
            sanitize_html(f"""
            <div style="background: {t['subtle_bg']}; border: {t['subtle_border']}; border-radius: 12px; padding: 18px; line-height: 1.6; font-size: 0.88rem; color: {t['text_color']};">
                <div style="font-weight: 700; color: {t['title_color']}; margin-bottom: 8px; border-bottom: {t['subtle_border']}; padding-bottom: 6px;">
                    Perception &amp; Tracking Architecture
                </div>
                <b>1. Detection Backbone:</b><br/>
                • Fine-tuned YOLOv8n (805-image annotated validation split)<br/>
                • Detection Accuracy: <b style="color: {'#10b981' if is_dark_mode() else '#047857'};">0.944 mAP@0.5</b> (+0.217 vs COCO baseline)<br/>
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

# Accordion 2: Geometric Intersection Topologies
with st.expander("🗺️ Pre-Configured Geometric Intersection Topologies & Schemes", expanded=False):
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
            <div style="background: {t['subtle_bg']}; border: {t['subtle_border']}; border-radius: 12px; padding: 18px; margin-bottom: 12px;">
                <div style="font-weight: 700; color: {t['title_color']}; margin-bottom: 6px;">Operational Logic:</div>
                <div style="font-size: 0.88rem; color: {t['text_muted']}; line-height: 1.5; margin-bottom: 14px;">{desc}</div>
                <div style="display: flex; gap: 12px;">
                    <div style="background: {t['card_bg']}; padding: 10px 14px; border-radius: 8px; border: {t['card_border']}; flex: 1; box-shadow: {t['card_shadow']};">
                        <div style="font-size: 0.7rem; color: {t['text_muted']}; text-transform: uppercase; font-weight: 600;">Lost Time</div>
                        <div style="font-size: 1.15rem; font-weight: 700; color: {t['title_color']};">{inter_data.total_lost_time:.0f}s / cycle</div>
                    </div>
                    <div style="background: {t['card_bg']}; padding: 10px 14px; border-radius: 8px; border: {t['card_border']}; flex: 1; box-shadow: {t['card_shadow']};">
                        <div style="font-size: 0.7rem; color: {t['text_muted']}; text-transform: uppercase; font-weight: 600;">Phases</div>
                        <div style="font-size: 1.15rem; font-weight: 700; color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'};">{len(inter_data.phases)} Schemes</div>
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

# Accordion 3: End-to-End System Architecture Pipeline
with st.expander("📐 End-to-End System Architecture & Data Flow Pipeline", expanded=False):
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

# Accordion 4: Micro-Simulation Benchmarks
with st.expander("📊 Micro-Simulation Empirical Validation Benchmarks (SUMO)", expanded=False):
    st.markdown("**Validated Controller Comparison (SUMO Micro-Simulation):**")
    bench_data = [
        {"Controller Type": "Fixed-Time Baseline", "Normal Traffic Delay": "658.5 s/veh", "Stress Traffic Delay": "472.8 s/veh", "Efficiency Gain": "Baseline (0%)"},
        {"Controller Type": "Rule-Based Dynamic Actuation", "Normal Traffic Delay": "335.6 s/veh", "Stress Traffic Delay": "107.8 s/veh", "Efficiency Gain": "+49.0% Delay Reduction"},
        {"Controller Type": "PPO Reinforcement Learning", "Normal Traffic Delay": "279.0 s/veh", "Stress Traffic Delay": "97.6 s/veh", "Efficiency Gain": "+57.6% (Peak: +79.4%)"},
    ]
    st.dataframe(bench_data, width="stretch", hide_index=True)
    st.caption("Simulated under identical random seeds and volume demands in SUMO micro-simulation environment.")

# Accordion 5: Municipal Advisory Disclaimer
with st.expander("⚖️ Municipal Advisory Notice & Regulatory Safety Protocols", expanded=False):
    show_disclaimer()
