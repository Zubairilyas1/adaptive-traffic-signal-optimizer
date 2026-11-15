"""OptiFlow ITS - Traffic Operations Command Center.

Enterprise Information Architecture & Visual Hierarchy:
1. Executive Command Header & Real-Time Subsystem Health Chips
2. Tier 1: Domain-Grouped Executive Telemetry Strip (Perception, Actuation, Optimization, Coordination)
3. Tier 2: Primary Operational Centerpiece: Interactive 4-Way Adaptive Intersection Physics Simulator
4. Tier 3: Municipal Command Studios · Sequential Order-of-Operations Pipeline:
   - Phase 1: Field Perception & Detection (Studios 01, 02, 03)
   - Phase 2: Adaptive Signal Optimization & Actuation (Studios 04, 05, 06)
   - Phase 3: Arterial Corridor Coordination (Studio 07)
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

from app.components.cards import render_studio_card, show_disclaimer
from app.components.state import init_state
from app.components.theme import (
    apply_theme,
    get_theme_tokens,
    is_dark_mode,
    render_header,
    render_kpi_grid,
    render_phase_divider,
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

# Global OptiFlow ITS Sidebar Header & Controls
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
    st.caption("Hardware: Edge CPU Inference")
    st.caption("Engine: OptiFlow Core v2.4")


def render_operations_hub() -> None:
    """Render the central operations command hub."""
    apply_theme()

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
        subtitle="Autonomous Microscopic Signal Optimization · Edge CV Perception · NEMA TS 2 Dual-Ring Coordination",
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
            "delta": "+21.7% mAP vs COCO",
            "delta_positive": True,
            "help": "IRC:106 classes: Car, Motorcycle, Bus, Rickshaw, Truck, Van, Tractor",
        },
        {
            "domain": "Actuation Domain",
            "label": "Clearance Cycle",
            "value": "1.0s Loop",
            "delta": "NEMA Dual-Ring TS 2",
            "delta_positive": True,
            "help": "Deterministic 1Hz dual-ring state machine clearance and gap-out cycle",
        },
        {
            "domain": "Optimization Domain",
            "label": "Control Regimes",
            "value": "3 Modes",
            "delta": "Webster · Gating",
            "delta_positive": True,
            "help": "Regime 1: Webster delay, Regime 2: Capacity stretch, Regime 3: Spillback gating",
        },
        {
            "domain": "Coordination Domain",
            "label": "Corridor Green Wave",
            "value": "850m Span",
            "delta": "3 Intersections",
            "delta_positive": True,
            "help": "Robertson dispersion across North Gate, Central Plaza, and South Boulevard",
        },
    ])

    st.divider()

    # ==============================================================================
    # 3. TIER 2: PRIMARY OPERATIONAL CENTERPIECE: 4-WAY ADAPTIVE PHYSICS DIGITAL TWIN
    # ==============================================================================
    st.subheader("Live Adaptive Intersection Physics & Signal Control Simulator")
    st.caption("Real-time Webster optimization, IDM car-following kinematics, dilemma zone safety, and emergency preemption:")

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
    # 4. TIER 3: MUNICIPAL COMMAND STUDIOS · SEQUENTIAL ORDER OF OPERATIONS PIPELINE
    # ==============================================================================
    st.subheader("Municipal Operations Consoles · Order of Operations")
    st.caption("Sequential engineering pipeline from edge perception to adaptive actuation and corridor synchronization:")

    # ------------------------------------------------------------------------------
    # PHASE 1: Field Perception & Detection (Studios 01, 02, 03)
    # ------------------------------------------------------------------------------
    render_phase_divider(1, "Field Perception & Surveillance")

    p1_c1, p1_c2, p1_c3 = st.columns(3)

    with p1_c1:
        st.markdown(
            render_studio_card(
                number="01",
                title="Video Analysis",
                category_badge="EDGE CV",
                description="Real-time vehicle detection, stopped-queue tracking, and red-light enforcement.",
                telemetry_tags=["0.944 mAP", "ByteTrack"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s1", type="secondary", use_container_width=True):
            st.switch_page(p1)

    with p1_c2:
        st.markdown(
            render_studio_card(
                number="02",
                title="Model Evaluation",
                category_badge="EVALUATION",
                description="Empirical validation, PR curves, and confusion matrix benchmarks.",
                telemetry_tags=["805 Images", "PR Curves"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s2", type="secondary", use_container_width=True):
            st.switch_page(p2)

    with p1_c3:
        st.markdown(
            render_studio_card(
                number="03",
                title="Live CCTV Ingestion",
                category_badge="SURVEILLANCE",
                description="Multi-camera RTSP ingestion, live HUD telemetry, and emergency dispatch.",
                telemetry_tags=["RTSP / H.264", "<28ms Latency"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s3", type="secondary", use_container_width=True):
            st.switch_page(p3)

    # ------------------------------------------------------------------------------
    # PHASE 2: Adaptive Signal Optimization & Actuation (Studios 04, 05, 06)
    # ------------------------------------------------------------------------------
    render_phase_divider(2, "Signal Optimization & NEMA Safety")

    p2_c1, p2_c2, p2_c3 = st.columns(3)

    with p2_c1:
        st.markdown(
            render_studio_card(
                number="04",
                title="Signal Timing Plan",
                category_badge="OPTIMIZATION",
                description="Webster delay minimization, dynamic split balancing, and thesis reports.",
                telemetry_tags=["Webster C₀", "HCM 2010"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s4", type="secondary", use_container_width=True):
            st.switch_page(p4)

    with p2_c2:
        st.markdown(
            render_studio_card(
                number="05",
                title="RL Digital Twin",
                category_badge="AI CONTROL",
                description="Closed-loop SUMO co-simulation and deep PPO policy evaluation.",
                telemetry_tags=["TraCI Co-Sim", "+57.6% Gain"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s5", type="secondary", use_container_width=True):
            st.switch_page(p5)

    with p2_c3:
        st.markdown(
            render_studio_card(
                number="06",
                title="NEMA TS 2 Controller",
                category_badge="SAFETY",
                description="Dual-ring 8-phase state machine with 4-barrier safety interlocks.",
                telemetry_tags=["NEMA TS 2", "4 Barriers"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s6", type="secondary", use_container_width=True):
            st.switch_page(p6)

    # ------------------------------------------------------------------------------
    # PHASE 3: Arterial Corridor Coordination (Studio 07)
    # ------------------------------------------------------------------------------
    render_phase_divider(3, "Arterial Corridor Coordination")

    st.markdown(
        render_studio_card(
            number="07",
            title="Arterial Corridor Green-Wave Coordination",
            category_badge="ARTERIAL NET",
            description="Robertson platoon dispersion, Time-Space progression bands, and multi-junction green-wave synchronization.",
            telemetry_tags=["Robertson F=0.447", "Time-Space CAD", "78.4% Stops Avoided", "-34.2% Travel Time"],
        ),
        unsafe_allow_html=True,
    )
    if st.button("Open Console →", key="btn_open_s7", type="secondary", use_container_width=True):
        st.switch_page(p7)

    st.divider()

    # ==============================================================================
    # 5. TIER 4: SUBSYSTEM TECHNICAL ARCHITECTURE & DEEP DIVES (ACCORDIONS)
    # ==============================================================================
    st.subheader("Subsystem Technical Architecture & Empirical Deep-Dives")
    st.caption("Engineering specifications, geometric topologies, pipeline architecture, and SUMO benchmarks:")

    t = get_theme_tokens()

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
                st.info("No recorded inspection clip found. Launch **Studio 01: Video Analysis** to run live detection.")

        with col_v2:
            st.markdown("##### Perception Subsystem Specifications")
            st.markdown(
                sanitize_html(f"""
                <div style="background: {t['subtle_bg']}; border: {t['subtle_border']}; border-radius: 12px; padding: 18px; line-height: 1.6; font-size: 0.88rem; color: {t['text_color']};">
                    <div style="font-weight: 700; color: {t['title_color']}; margin-bottom: 8px; border-bottom: {t['subtle_border']}; padding-bottom: 6px;">
                        Perception &amp; Tracking Architecture
                    </div>
                    <b>1. Detection Backbone:</b><br/>
                    • Fine-tuned YOLOv8n (805-image validation split)<br/>
                    • Accuracy: <b style="color: {'#10b981' if is_dark_mode() else '#047857'};">0.944 mAP@0.5</b> (+21.7% vs COCO baseline)<br/>
                    • 7 IRC:106 vehicle classes<br/><br/>
                    <b>2. Kinematics &amp; Tracking:</b><br/>
                    • ByteTrack with Kalman motion prediction<br/>
                    • Halted queues (&lt;5 km/h) separated from flowing traffic<br/><br/>
                    <b>3. Metric Homography &amp; Calibrations:</b><br/>
                    • 4-point IPM homography computing physical distance ($m$)<br/>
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


# ==============================================================================
# MULTIPAGE NAVIGATION ARCHITECTURE
# ==============================================================================
p_hub = st.Page(render_operations_hub, title="Operations Hub", icon=":material/dashboard:", default=True)
p1 = st.Page("pages/1_Intersection_Analysis.py", title="01 · Video Analysis", icon=":material/videocam:")
p2 = st.Page("pages/3_Model_and_Metrics.py", title="02 · Model Evaluation", icon=":material/analytics:")
p3 = st.Page("pages/6_Live_CCTV_Studio.py", title="03 · Live CCTV Ingestion", icon=":material/sensors:")
p4 = st.Page("pages/2_Signal_Plan.py", title="04 · Signal Timing Plan", icon=":material/traffic:")
p5 = st.Page("pages/4_RL_Signal_Control.py", title="05 · RL Digital Twin", icon=":material/memory:")
p6 = st.Page("pages/5_NEMA_8Phase_Studio.py", title="06 · NEMA TS 2 Controller", icon=":material/shield:")
p7 = st.Page("pages/7_Corridor_Coordination.py", title="07 · Arterial Green-Wave", icon=":material/route:")

pg = st.navigation({
    "Operations": [p_hub],
    "Phase 1 · Field Perception": [p1, p2, p3],
    "Phase 2 · Signal Optimization": [p4, p5, p6],
    "Phase 3 · Arterial Corridor": [p7],
})

pg.run()
