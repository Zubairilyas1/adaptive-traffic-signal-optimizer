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
        "Fine-tuned YOLOv8n (7 classes)": config.BEST_WEIGHTS,
        "Baseline YOLOv8n (COCO-pretrained)": config.COCO_WEIGHTS,
    }
    selected_name = st.selectbox(
        "Active Model Weights",
        list(weights_options.keys()),
        index=0,
        key="active_weights_choice",
    )
    # Studio 01 loads the detector from "detector_weights" (this used to write a
    # different key, so the selector had no effect)
    st.session_state["detector_weights"] = str(weights_options[selected_name])

    st.divider()
    with st.expander("Glossary", expanded=False):
        st.markdown(
            """
- **PCU** (passenger car unit): a vehicle's road-space weight relative to a car (bus > 1, motorcycle < 1).
- **Flow ratio y = q / s**: arrival flow over saturation flow for a phase; **Y** is the sum over phases.
- **x (degree of saturation)**: y·C/g. x >= 1 means the queue cannot clear within a cycle.
- **Webster cycle**: C0 = (1.5L + 5)/(1 - Y), with L the total lost time.
- **IPM / homography**: maps image pixels to road metres from four surveyed points.
- **Gap-out / max-out**: green ends when no vehicle arrives for the gap time / when max green is reached after a call.
- **Yellow / all-red**: ITE clearance intervals that let vehicles stop or clear before the next green.
- **NEMA dual ring**: 8 phases in two rings; a barrier keeps conflicting movements from being green together.
- **Offset θ**: when a junction's arterial green starts in the common cycle (green wave: θ = d/v mod C).
- **mAP@0.5**: detection accuracy averaged over classes at 50% box overlap.
- **MAE / R²**: count error per image / agreement of predicted and true counts.
"""
        )
    st.caption("Hardware: CPU inference")


def _det_line() -> str:
    """Detection accuracy sentence from reports/results_summary.json."""
    try:
        from src.reports import verified_results as vr

        d = vr.detection()
        return (f"{d['finetuned_map50_7cls']:.3f} mAP@0.5 (7 classes); "
                f"{d['coco_map50_4cls']:.3f} -> {d['finetuned_map50_4cls']:.3f} on the 4 COCO classes")
    except Exception:  # noqa: BLE001
        return "benchmark not run yet"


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
    # Every number below comes from reports/results_summary.json (verified_results)
    # or from the code itself; nothing is typed in by hand.
    from src.decision.clearance import DEFAULT_ALL_RED_S, DEFAULT_YELLOW_S
    from src.reports import verified_results as vr

    try:
        det = vr.detection()
        det_delta = f"+{det['delta_map50_4cls']:.3f} mAP@0.5 vs COCO (4 shared classes)"
    except Exception:  # noqa: BLE001 - results not generated yet
        det_delta = "Benchmark not run yet"
    try:
        cor = vr.corridor_headline()
        cor_value = f"{-cor['travel_time_reduction_pct']:+.0f}%"
        cor_delta = f"Travel time, green wave vs simultaneous offsets ({cor['n_seeds']} SUMO seeds)"
    except Exception:  # noqa: BLE001
        cor_value, cor_delta = "Not measured", "Run scripts/run_corridor_experiment.py"

    render_kpi_grid([
        {
            "domain": "Perception Domain",
            "label": "Vehicle Detection",
            "value": f"{len(config.TARGET_CLASS_NAMES)} Classes",
            "delta": det_delta,
            "delta_positive": True,
            "help": "Car, Motorcycle, Autorickshaw, Van, Tractor, Bus, Truck. The gain is measured on the "
                    "4 classes COCO also detects, on the same test split.",
        },
        {
            "domain": "Actuation Domain",
            "label": "Clearance Intervals",
            "value": f"{DEFAULT_YELLOW_S:.2f}s / {DEFAULT_ALL_RED_S:.2f}s",
            "delta": "ITE yellow / all-red",
            "delta_positive": True,
            "help": "ITE kinematic formulas at 50 km/h and a 20 m crossing (src/decision/clearance.py).",
        },
        {
            "domain": "Optimization Domain",
            "label": "Control Regimes",
            "value": "3 Regimes",
            "delta": "Webster · C_max · equal saturation",
            "delta_positive": True,
            "help": "Y < 0.85: Webster cycle; 0.85-0.95: Webster cycle clamped to C_max; "
                    ">= 0.95: C_max with greens that equalise the degree of saturation.",
        },
        {
            "domain": "Coordination Domain",
            "label": "Corridor Green Wave",
            "value": cor_value,
            "delta": cor_delta,
            "delta_positive": True,
            "help": "3-junction arterial in SUMO, offsets theta = (d/v) mod C, paired seeds with 95% CIs.",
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
        st.iframe(proto_html, height=720)  # app-authored HTML (trusted)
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
                telemetry_tags=["YOLOv8n · 7 classes", "ByteTrack"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s1", type="secondary", width="stretch"):
            st.switch_page(p1)

    with p1_c2:
        st.markdown(
            render_studio_card(
                number="02",
                title="Model Evaluation",
                category_badge="EVALUATION",
                description="Empirical validation, PR curves, and confusion matrix benchmarks.",
                telemetry_tags=["Held-out test split", "PR Curves"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s2", type="secondary", width="stretch"):
            st.switch_page(p2)

    with p1_c3:
        st.markdown(
            render_studio_card(
                number="03",
                title="Live CCTV Ingestion",
                category_badge="SURVEILLANCE",
                description="Multi-camera RTSP ingestion, live HUD telemetry, and emergency dispatch.",
                telemetry_tags=["RTSP / H.264", "Fail-safe watchdog"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s3", type="secondary", width="stretch"):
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
        if st.button("Open Console →", key="btn_open_s4", type="secondary", width="stretch"):
            st.switch_page(p4)

    with p2_c2:
        st.markdown(
            render_studio_card(
                number="05",
                title="RL Digital Twin",
                category_badge="AI CONTROL",
                description="Closed-loop SUMO co-simulation and deep PPO policy evaluation.",
                telemetry_tags=["TraCI Co-Sim", "Paired-Seed Benchmarks"],
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Console →", key="btn_open_s5", type="secondary", width="stretch"):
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
        if st.button("Open Console →", key="btn_open_s6", type="secondary", width="stretch"):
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
            telemetry_tags=["Robertson Dispersion", "Time-Space Diagram", "SUMO Paired Seeds", "95% CI Benchmarks"],
        ),
        unsafe_allow_html=True,
    )
    if st.button("Open Console →", key="btn_open_s7", type="secondary", width="stretch"):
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
                names = [v.name for v in annotated]
                default_idx = 0
                for i, n in enumerate(names):
                    if "traffic_clip" in n or "street_clip" in n:
                        default_idx = i
                        break
                chosen_name = st.selectbox("Recorded Inspection Clip", names, index=default_idx, label_visibility="collapsed")
                chosen = next((v for v in annotated if v.name == chosen_name), annotated[0])
                if chosen.exists():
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
                    • Fine-tuned YOLOv8n, evaluated on the held-out test split<br/>
                    • Accuracy: <b style="color: {'#10b981' if is_dark_mode() else '#047857'};">{_det_line()}</b><br/>
                    • 7 vehicle classes (PCU factors are literature values, not IRC-verified)<br/><br/>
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
        # st.markdown cannot render mermaid (it showed as a code block); Graphviz renders offline.
        st.graphviz_chart(
            """
            digraph G {
                rankdir=LR; bgcolor="transparent";
                node [shape=box, style="rounded,filled", fillcolor="#eef2ff", color="#6366f1",
                      fontname="Helvetica", fontsize=10];
                edge [color="#64748b"];
                V [label="Intersection video"];
                Y [label="YOLOv8n + ByteTrack"];
                L [label="Lane ROIs: one count per track"];
                K [label="IPM homography + Kalman:
halted vs flowing, metres"];
                P [label="PCU weighting -> flow ratios"];
                W [label="Webster, 3 regimes
(bounded greens)"];
                A [label="Actuator / NEMA dual ring
ITE yellow + all-red"];
                F [label="Fail-safe supervisor"];
                H [label="Signal output + HUD"];
                V -> Y -> L -> P -> W -> A -> F -> H;
                Y -> K -> A;
            }
            """,
            width="stretch",
        )
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(
                r"""
                **Analysis & Perception Layer:**
                - **Fine-tuned YOLOv8n:** 7 vehicle classes for mixed South-Asian traffic (incl. autorickshaw, tractor).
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
        st.markdown("**Controller Comparison (SUMO, read from `reports/figures/rl_comparison.json`):**")
        import json as _json
        rl_path = config.FIGURES_DIR / "rl_comparison.json"
        rl = _json.loads(rl_path.read_text(encoding="utf-8")) if rl_path.exists() else {}
        if "paired_vs_fixed_time" in rl:
            stress_by = {r["controller"]: r for r in rl["stress"]}
            rows = []
            for r in rl["normal"]:
                name = r["controller"]
                row = {
                    "Controller": name,
                    "Normal Delay (s/veh)": round(r["mean_delay_s"], 1),
                    "Stress Delay (s/veh)": round(stress_by[name]["mean_delay_s"], 1),
                }
                for scen in ("normal", "stress"):
                    c = rl["paired_vs_fixed_time"][scen].get(name)
                    row[f"vs Fixed ({scen})"] = "baseline" if c is None else f"{-c['pct_reduction']:+.1f}% delay"
                rows.append(row)
            st.dataframe(rows, width="stretch", hide_index=True)
            st.caption(f"{len(rl['seeds'])} paired seeds. Delay = timeLoss + departDelay over all generated vehicles.")
        else:
            st.info("Run `python scripts/evaluate_controllers.py` to generate benchmarks.")

    # Accordion 5: Municipal Advisory Disclaimer
    with st.expander("⚖️ Municipal Advisory Notice & Regulatory Safety Protocols", expanded=False):
        show_disclaimer()


# ==============================================================================
# MULTIPAGE NAVIGATION ARCHITECTURE
# ==============================================================================
p_hub = st.Page(render_operations_hub, title="Operations Hub", icon=":material/dashboard:", default=True)
p1 = st.Page("studios/1_Intersection_Analysis.py", title="01 · Video Analysis", icon=":material/videocam:", url_path="video-analysis")
p2 = st.Page("studios/3_Model_and_Metrics.py", title="02 · Model Evaluation", icon=":material/analytics:", url_path="model-evaluation")
p3 = st.Page("studios/6_Live_CCTV_Studio.py", title="03 · Live CCTV Ingestion", icon=":material/sensors:", url_path="live-cctv")
p4 = st.Page("studios/2_Signal_Plan.py", title="04 · Signal Timing Plan", icon=":material/traffic:", url_path="signal-plan")
p5 = st.Page("studios/4_RL_Signal_Control.py", title="05 · RL Digital Twin", icon=":material/memory:", url_path="rl-digital-twin")
p6 = st.Page("studios/5_NEMA_8Phase_Studio.py", title="06 · NEMA TS 2 Controller", icon=":material/shield:", url_path="nema-controller")
p7 = st.Page("studios/7_Corridor_Coordination.py", title="07 · Arterial Green-Wave", icon=":material/route:", url_path="green-wave")

pg = st.navigation({
    "Operations": [p_hub],
    "Phase 1 · Field Perception": [p1, p2, p3],
    "Phase 2 · Signal Optimization": [p4, p5, p6],
    "Phase 3 · Arterial Corridor": [p7],
})

pg.run()
