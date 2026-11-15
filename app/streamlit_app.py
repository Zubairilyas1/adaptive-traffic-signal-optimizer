"""OptiFlow ITS - Traffic Operations Command Center.

Enterprise Information Architecture & Visual Hierarchy:
1. System Banner: Live real-time subsystem status chips
2. Core Telemetry: Grouped high-level system capability metrics
3. Centerpiece: Interactive 850m Arterial Corridor Digital Twin
4. Subsystem Deep-Dive Deck: Domain-grouped technical tabs (Perception, Topologies, Architecture, Benchmarks)
5. Operations Launchpad: Grouped direct access consoles (Field Perception vs. Actuation & Coordination)
6. Municipal Advisory Notice: Certified regulatory disclaimer
"""

from __future__ import annotations

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

from app.components.cards import show_disclaimer
from app.components.state import init_state
from app.components.theme import apply_theme, render_header, render_kpi_grid
from app.utils import demo_video_path, list_annotated_videos, list_intersections, list_sample_clips
from src import config
from src.decision.intersection import load_intersection

st.set_page_config(
    page_title="OptiFlow ITS · Command Center",
    page_icon="🚦",
    layout="wide",
)

init_state()
apply_theme()

# Sidebar: Global Model Configuration
with st.sidebar:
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
    st.caption("OptiFlow ITS Engine v2.4")
    st.caption("Hardware Mode: CPU Inference")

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
# 2. CORE TELEMETRY STRIP (GROUPED CAPABILITY METRICS)
# ==============================================================================
render_kpi_grid([
    {
        "label": "Edge Perception",
        "value": f"{len(config.TARGET_CLASS_NAMES)} Classes",
        "delta": "0.944 mAP@0.5 Val",
        "delta_positive": True,
        "icon": None,
        "help": "IRC:106 heterogeneous vehicle classes: Car, Bike, Bus, Rickshaw, Truck, Van, Tractor",
    },
    {
        "label": "Actuation Cycle",
        "value": "1.0 s",
        "delta": "Dual-Ring Real-Time Loop",
        "delta_positive": True,
        "icon": None,
        "help": "NEMA TS 2 deterministic dual-ring clearance interlock loop frequency",
    },
    {
        "label": "Control Regimes",
        "value": "3 Modes",
        "delta": "Webster + Gating + Preempt",
        "delta_positive": True,
        "icon": None,
        "help": "Regime 1: Webster delay minimization, Regime 2: Capacity stretch, Regime 3: Spillback gating",
    },
    {
        "label": "Green Wave Span",
        "value": "850 m",
        "delta": "3 Coordinated Junctions",
        "delta_positive": True,
        "icon": None,
        "help": "Multi-intersection arterial green-wave progression with Robertson dispersion smoothing",
    },
])

st.divider()

# ==============================================================================
# 3. PRIMARY OPERATIONAL CENTERPIECE: ARTERIAL DIGITAL TWIN
# ==============================================================================
st.subheader("Arterial Corridor Operations · 850m Digital Twin")
st.caption("Interactive co-simulation of Robertson's platoon dispersion, dynamic queue offset flushing, and NEMA TS 2 signal clearance across 3 adjacent junctions:")

proto_static = config.ROOT / "app" / "static" / "prototype_apple_sleek.html"
if proto_static.exists():
    proto_html = proto_static.read_text(encoding="utf-8")
    components.html(proto_html, height=515, scrolling=False)
else:
    st.info("Interactive arterial simulation module ready.")

st.divider()

# ==============================================================================
# 4. SUBSYSTEM TECHNICAL DEEP-DIVE (DOMAIN-GROUPED INSPECTION TABS)
# ==============================================================================
st.subheader("Subsystem Technical Architecture & Inspection")
st.caption("Explore component configurations, geometric routing schemes, perception models, and empirical benchmark data:")

tab_vision, tab_topo, tab_arch, tab_benchmarks = st.tabs([
    "Computer Vision & Edge Perception",
    "Network Topologies & Lane Routing",
    "System Architecture & Pipeline",
    "Micro-Simulation Benchmarks",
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
            which = st.selectbox("Select Annotated Inspection Stream", [p.name for p in annotated], key="home_ann_select")
            chosen = next((p for p in annotated if p.name == which), None)
            if chosen and chosen.exists():
                st.video(str(chosen))
                st.caption(f"Inspection stream: `{chosen.name}` with live 3-aspect signal lights and kinematic decision overlay.")
                video_loaded = True

        if not video_loaded:
            demo = demo_video_path()
            if demo is not None and demo.exists():
                st.video(str(demo))
                st.caption("Benchmark demonstration clip with real-time HUD telemetry overlay.")
                video_loaded = True

        if not video_loaded:
            st.info("No recorded inspection clip found. Launch **1 · Intersection Analysis Console** to run live detection.")

    with col_v2:
        st.markdown("##### Perception Subsystem Specifications")
        st.markdown(
            f"""
            <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 18px; line-height: 1.6; font-size: 0.88rem;">
                <div style="font-weight: 700; color: #ffffff; margin-bottom: 8px;">Perception &amp; Tracking Specifications:</div>
                • <b>Detection Backbone:</b> Fine-tuned YOLOv8n (805-image annotated validation split)<br/>
                • <b>Detection Accuracy:</b> <b style="color: #10b981;">0.944 mAP@0.5</b> (+0.217 vs COCO baseline)<br/>
                • <b>Vehicle Classification:</b> 7 IRC:106 classes (Car, Motorcycle, Bus, Autorickshaw, Truck, Van, Tractor)<br/>
                • <b>Tracking Algorithm:</b> ByteTrack with Kalman motion prediction &amp; IoU matching<br/>
                • <b>Kinematic Decomposition:</b> True halted queues (<5 km/h) separated from flowing traffic<br/>
                • <b>Metric Calibration:</b> 4-point homography Inverse Perspective Mapping (IPM) computing physical queue distance in meters ($m$)<br/>
                • <b>Sampling Rate:</b> Adaptive stride (1–8 frames) for real-time edge CPU inference
            </div>
            """,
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
            st.markdown(f"""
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
            """, unsafe_allow_html=True)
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
# 5. MUNICIPAL OPERATIONS LAUNCHPAD (GROUPED BY SPECIALIZED WORKFLOW DOMAIN)
# ==============================================================================
st.subheader("Command Studios & Operational Consoles")
st.caption("Direct operator access to real-time analysis, adaptive timing, safety interlocks, and corridor coordination:")

col_launch1, col_launch2 = st.columns(2)

with col_launch1:
    st.markdown(
        """
        <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 20px; min-height: 220px; display: flex; flex-col; justify-content: space-between;">
            <div>
                <div style="font-size: 0.72rem; font-weight: 700; color: #60a5fa; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Subsystem 1</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: #ffffff; margin-bottom: 6px;">Perception &amp; Field Enforcement</div>
                <div style="font-size: 0.85rem; color: #94a3b8; line-height: 1.5; margin-bottom: 12px;">
                    Execute edge video inference, kinematic queue tracking, stopped-flow velocity segregation, and automated red-light enforcement with cryptographic SQLite violation logging.
                </div>
                <div style="font-size: 0.78rem; color: #cbd5e1; line-height: 1.6;">
                    • <b>Studio 1:</b> Intersection Analysis &amp; Enforcement Console<br/>
                    • <b>Studio 6:</b> Live CCTV &amp; RTSP Stream Ingestion Studio
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
    if st.button("Open Intersection Analysis Console →", type="primary", use_container_width=True):
        st.switch_page("pages/1_Intersection_Analysis.py")

with col_launch2:
    st.markdown(
        """
        <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 20px; min-height: 220px; display: flex; flex-col; justify-content: space-between;">
            <div>
                <div style="font-size: 0.72rem; font-weight: 700; color: #10b981; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Subsystem 2</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: #ffffff; margin-bottom: 6px;">Control, Optimization &amp; Coordination</div>
                <div style="font-size: 0.85rem; color: #94a3b8; line-height: 1.5; margin-bottom: 12px;">
                    Supervise Webster delay minimization, NEMA TS 2 dual-ring barrier locks, TraCI micro-simulation co-simulation, Robertson platoon dispersion, and corridor green waves.
                </div>
                <div style="font-size: 0.78rem; color: #cbd5e1; line-height: 1.6;">
                    • <b>Studio 2:</b> Signal Timing Plan &amp; Delay Benchmarks<br/>
                    • <b>Studio 4:</b> RL Signal Control &amp; Digital Twin<br/>
                    • <b>Studio 5:</b> NEMA TS 2 Dual-Ring 8-Phase Studio<br/>
                    • <b>Studio 7:</b> Arterial Corridor Coordination Studio
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
    if st.button("Open Arterial Corridor Studio →", use_container_width=True):
        st.switch_page("pages/7_Corridor_Coordination.py")

# ==============================================================================
# 6. MUNICIPAL ADVISORY FOOTER
# ==============================================================================
show_disclaimer()
