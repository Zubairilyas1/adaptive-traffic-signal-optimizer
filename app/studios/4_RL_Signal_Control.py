"""Page 4 - Autonomous RL Signal Control & Digital Twin Studio.

Features:
1. Live Digital Twin Co-Simulation: Real-time CV perception synchronized with SUMO TraCI physics
2. Interactive Policy Playground: Tactile queue manipulation comparing PPO vs Actuated vs Fixed-Time
3. Empirical Micro-Simulation Benchmarks: Monte Carlo validated delay reduction metrics
"""

from __future__ import annotations

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

from datetime import datetime
import json
from typing import Optional
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from app.components.cards import render_executive_kpi_card_row, show_disclaimer
from app.components.state import init_state
from app.components.theme import (
    apply_theme,
    get_theme_tokens,
    is_dark_mode,
    render_breadcrumb,
    render_header,
    sanitize_html,
)
from src import config
from src.db.database import log_digital_twin_step
from src.rl.live_policy import (
    LivePolicyActuator,
    LivePPOController,
    LiveSignalAspect,
    RICH_OBS_DIM,
    assemble_observation,
    assemble_rich_observation,
)
from src.sumo.co_simulation import DigitalTwinSynchronizer, DigitalTwinTelemetry

init_state()
apply_theme()

render_breadcrumb("AUTONOMOUS CONTROL > DIGITAL TWIN & RL STUDIO")
render_header(
    title="Reinforcement Learning Signal Control & Digital Twin",
    subtitle="Closed-Loop Digital Twin: Live perception synchronization, interactive policy sandbox, and micro-simulation benchmarks",
    chips=[
        ("DIGITAL TWIN: TRACI + CV SYNC", "chip-green"),
        ("POLICY: NEURAL PPO (ACTOR-CRITIC)", "chip-blue"),
        ("SAFETY: NEMA TS2 CLEARANCE", "chip-amber"),
    ],
)

tab_twin, tab_playground, tab_benchmarks, tab_replay = st.tabs([
    "Digital Twin Co-Simulation",
    "Interactive Policy Playground",
    "Empirical Benchmarks",
    "Side-by-Side Replay",
])


# ==============================================================================
# TAB 1: LIVE DIGITAL TWIN CO-SIMULATION
# ==============================================================================
with tab_twin:
    st.subheader("Closed-Loop Digital Twin: Video Perception ⟷ SUMO TraCI Physics")
    st.markdown(
        "Run the SUMO micro-simulation in **real-time lockstep** with edge vehicle perception. "
        "Vehicles detected on camera are dynamically injected into incoming intersection approaches (`N2C`, `S2C`, `E2C`, `W2C`), "
        "while the selected controller actuates physical signal clearance intervals."
    )

    # Initialize twin session state
    if "twin_sync" not in st.session_state:
        st.session_state["twin_sync"] = None
    if "twin_actuator" not in st.session_state:
        st.session_state["twin_actuator"] = LivePolicyActuator(
            controller_type="ppo", min_green=10.0  # ITE yellow / all-red defaults from clearance.py
        )
    if "twin_telemetry" not in st.session_state:
        st.session_state["twin_telemetry"] = None
    if "twin_history" not in st.session_state:
        st.session_state["twin_history"] = []
    if "twin_step_count" not in st.session_state:
        st.session_state["twin_step_count"] = 0
    if "twin_camera_queues" not in st.session_state:
        st.session_state["twin_camera_queues"] = {"N": 4.0, "S": 3.0, "E": 1.0, "W": 2.0}

    # Configuration Toolbar
    c_ctrl, c_demand = st.columns([1, 1])

    with c_ctrl:
        ctrl_mode = st.selectbox(
            "Signal Controller Mode",
            ["Neural PPO Agent", "Rule-Based Actuated", "Pre-Timed Fixed Baseline"],
            index=0,
            key="twin_ctrl_select",
        )
        ctrl_key = "ppo" if "PPO" in ctrl_mode else ("actuated" if "Rule-Based" in ctrl_mode else "fixed")
        st.session_state["twin_actuator"].set_controller(ctrl_key)

    with c_demand:
        demand_profile = st.selectbox(
            "Background Traffic Demand",
            [
                "Camera Feed Injection (0 bg veh/h)",
                "Balanced Moderate (1000 veh/h)",
                "Asymmetric Stress (2400 veh/h)",
            ],
            index=0,
            key="twin_demand_select",
        )

    # Resolve demand dict
    if "Camera Feed" in demand_profile:
        active_demand = {"N": 0, "S": 0, "E": 0, "W": 0}
    elif "Balanced" in demand_profile:
        active_demand = {"N": 1000, "S": 1000, "E": 600, "W": 600}
    else:
        active_demand = {"N": 2400, "S": 400, "E": 600, "W": 300}

    # A new demand needs a new simulation: restart instead of silently ignoring it.
    demand_key = repr(sorted(active_demand.items()))
    if st.session_state.get("twin_demand_key") not in (None, demand_key) and st.session_state.get("twin_sync"):
        st.session_state["twin_sync"].close()
        st.session_state["twin_sync"] = None
        st.session_state["twin_telemetry"] = None
        st.session_state["twin_history"] = []
        st.session_state["twin_step_count"] = 0
        st.toast("Demand changed: the simulation was restarted with the new demand.")
    st.session_state["twin_demand_key"] = demand_key

    def _ensure_twin_running():
        sync = st.session_state.get("twin_sync")
        if sync is None or not sync.is_running:
            with st.spinner("Starting SUMO digital twin ..."):
                sync = DigitalTwinSynchronizer(
                    demand=active_demand,
                    duration=3600.0,
                    step_size=1.0,
                    min_green=10.0,
                )
                telem = sync.start(seed=42)
            st.session_state["twin_sync"] = sync
            st.session_state["twin_telemetry"] = telem
            st.session_state["twin_step_count"] = 0
            st.session_state["twin_history"] = [telem.to_dict()]
        return sync

    st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
    b1, b2, b3 = st.columns([1, 1, 1])
    do_step1 = b1.button("Step (1s)", type="primary", width="stretch")
    do_step5 = b2.button("Fast-Forward (5s)", width="stretch")
    do_reset = b3.button("Reset Simulation", width="stretch")

    if do_reset:
        if st.session_state.get("twin_sync") is not None:
            st.session_state["twin_sync"].close()
        st.session_state["twin_sync"] = None
        st.session_state["twin_telemetry"] = None
        st.session_state["twin_history"] = []
        st.session_state["twin_step_count"] = 0
        st.session_state["twin_actuator"].reset(phase=0)
        st.toast("Co-simulation reset.")
        st.rerun()

    # Step Execution
    steps_to_run = 1 if do_step1 else (5 if do_step5 else 0)
    if steps_to_run > 0:
        sync = _ensure_twin_running()
        actuator: LivePolicyActuator = st.session_state["twin_actuator"]

        for _ in range(steps_to_run):
            # 1. Inject vehicle from camera queues if camera demand is positive
            st.session_state["twin_step_count"] += 1
            step_num = st.session_state["twin_step_count"]

            cam_q = st.session_state["twin_camera_queues"]
            # Inject vehicle on North approach every 3 steps, East every 5 steps
            if step_num % 3 == 0:
                sync.inject(track_id=step_num * 10 + 1, class_name="car", approach="N")
            if step_num % 5 == 0:
                sync.inject(track_id=step_num * 10 + 2, class_name="bus", approach="E")
            if step_num % 7 == 0:
                sync.inject(track_id=step_num * 10 + 3, class_name="motorcycle", approach="S")

            # 2. Evaluate Actuator Policy on current SUMO queues
            current_telem = st.session_state.get("twin_telemetry")
            queues_for_policy = current_telem.queues_sumo if current_telem else cam_q
            decision = actuator.step(queues_for_policy, dt=1.0)

            # 3. Synchronize decision to SUMO TraCI
            action_code = 1 if (decision.active_aspect == LiveSignalAspect.YELLOW and decision.time_in_state_s <= 1.0) else 0

            # Step the simulation
            telem = sync.step(
                video_time=float(step_num),
                camera_queues=cam_q,
                action=action_code if action_code == 1 else None,
            )

            # 4. Sync TraCI TLS state directly
            if sync.env and sync.env.conn and sync.env.tls_id:
                actuator.sync_to_traci(sync.env.conn, sync.env.tls_id, sync.env._states)

            # 5. Log to SQLite
            log_digital_twin_step(
                session_id="ui_twin_session",
                timestamp=float(step_num),
                sim_time=telem.sim_time,
                queues_cam=telem.queues_cam,
                queues_sumo=telem.queues_sumo,
                divergence_mae=telem.divergence_mae,
                active_phase=telem.active_phase,
                active_aspect=telem.active_aspect,
                controller_type=ctrl_key.upper(),
                action_taken=decision.action,
                step_reward=-sum(telem.queues_sumo.values()),
            )

            st.session_state["twin_telemetry"] = telem
            st.session_state["twin_history"].append(telem.to_dict())
            if len(st.session_state["twin_history"]) > 60:
                st.session_state["twin_history"].pop(0)

        st.rerun()

    # Active Telemetry Snapshot
    telem: Optional[DigitalTwinTelemetry] = st.session_state.get("twin_telemetry")
    if telem is None:
        st.info("The digital twin is not running. Press **Step (1s)** or **Fast-Forward (5s)** to start "
                "a SUMO simulation with the selected controller and demand.")
    else:

        # Render Side-by-Side Viewport
        col_cv, col_sumo = st.columns([1, 1.2])

        with col_cv:
            st.markdown("##### Edge Perception Feed & Live Injection")
            st.caption("Real-world vehicle detections (YOLOv8 + ByteTrack) driving dynamic TraCI spawns:")

            # Interactive Camera Queue Tweak
            q_cols = st.columns(4)
            q_n = q_cols[0].number_input("N Queue", min_value=0.0, max_value=25.0, value=float(st.session_state["twin_camera_queues"]["N"]), step=0.5)
            q_s = q_cols[1].number_input("S Queue", min_value=0.0, max_value=25.0, value=float(st.session_state["twin_camera_queues"]["S"]), step=0.5)
            q_e = q_cols[2].number_input("E Queue", min_value=0.0, max_value=25.0, value=float(st.session_state["twin_camera_queues"]["E"]), step=0.5)
            q_w = q_cols[3].number_input("W Queue", min_value=0.0, max_value=25.0, value=float(st.session_state["twin_camera_queues"]["W"]), step=0.5)
            st.session_state["twin_camera_queues"] = {"N": q_n, "S": q_s, "E": q_e, "W": q_w}

            # Perception Stream Stats
            t_card = get_theme_tokens()
            st.markdown(
                sanitize_html(f"""
                <div style="background: {t_card['card_bg']}; border: {t_card['card_border']}; border-radius: 10px; padding: 14px; margin-top: 10px; box-shadow: {t_card['card_shadow']};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <span style="font-size: 0.85rem; font-weight: 700; color: {t_card['title_color']};">Camera Stream Status</span>
                        <span style="background: {'rgba(16, 185, 129, 0.15)' if is_dark_mode() else '#ecfdf5'}; color: {'#34d399' if is_dark_mode() else '#047857'}; border: 1px solid {'rgba(52, 211, 153, 0.25)' if is_dark_mode() else '#a7f3d0'}; font-size: 0.72rem; padding: 2px 8px; border-radius: 4px; font-weight: 700;">{'RUNNING' if (st.session_state.get('twin_sync') and st.session_state['twin_sync'].is_running) else 'STOPPED'}</span>
                    </div>
                    <div style="font-size: 0.8rem; color: {t_card['text_muted']}; line-height: 1.6;">
                        • Injected Vehicles to SUMO: <b style="color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'};">{telem.injected_count if telem else 0}</b><br/>
                        • Active Physical Vehicles in Sim: <b style="color: {t_card['title_color']};">{telem.active_vehicles if telem else 0}</b><br/>
                        • Simulation step: <b style="color: {t_card['title_color']};">Δt = 1.0 s</b><br/>
                        • Camera vs SUMO queue divergence (MAE): <b style="color: {t_card['title_color']};">{telem.divergence_mae:.2f} veh</b>
                    </div>
                </div>
                """),
                unsafe_allow_html=True,
            )

            inj_b1, inj_b2 = st.columns(2)
            if inj_b1.button("Spawn Car (North)", width="stretch"):
                _ensure_twin_running()
                st.session_state["twin_sync"].inject(track_id=np.random.randint(100, 999), class_name="car", approach="N")
                st.toast("Car queued on the North approach: it enters SUMO at the next step.")
            if inj_b2.button("Spawn Bus (East)", width="stretch"):
                _ensure_twin_running()
                st.session_state["twin_sync"].inject(track_id=np.random.randint(100, 999), class_name="bus", approach="E")
                st.toast("Bus queued on the East approach: it enters SUMO at the next step.")

        with col_sumo:
            st.markdown("##### Live SUMO Intersection Physics (Node C)")
            st.caption("Real-time TraCI physics state & NEMA signal aspect display:")

            # Derive aspect visual colors
            active_phase = telem.active_phase if telem else 0
            active_aspect = telem.active_aspect if telem else "GREEN"

            ns_is_green = (active_phase == 0 and active_aspect == "GREEN")
            ns_is_yellow = (active_phase == 0 and active_aspect == "YELLOW")
            ns_light_color = "#00ff9d" if ns_is_green else ("#ffaa00" if ns_is_yellow else "#ff3366")
            ns_light_glow = f"0 0 16px {ns_light_color}66"

            ew_is_green = (active_phase == 1 and active_aspect == "GREEN")
            ew_is_yellow = (active_phase == 1 and active_aspect == "YELLOW")
            ew_light_color = "#00ff9d" if ew_is_green else ("#ffaa00" if ew_is_yellow else "#ff3366")
            ew_light_glow = f"0 0 16px {ew_light_color}66"

            q_sumo = telem.queues_sumo if telem else {"N": 0, "S": 0, "E": 0, "W": 0}

            # 2D Intersection Schematic Canvas in SVG (palette follows the light/dark toggle)
            _dk = is_dark_mode()
            _bg, _road, _box, _pill, _stroke, _qtxt = (
                ("#090e1a", "#141f36", "#1e293b", "#0d1424", "#334155", "#00f0ff") if _dk
                else ("#eef2f7", "#cbd5e1", "#94a3b8", "#ffffff", "#94a3b8", "#1d4ed8")
            )
            schematic_svg = sanitize_html(f"""
            <div style="background: {_bg}; border: 1px solid {_stroke}; border-radius: 8px; padding: 10px; display: flex; justify-content: center;">
                <svg width="340" height="260" viewBox="0 0 340 260" style="max-width: 100%;">
                    <!-- Road Corridors -->
                    <rect x="130" y="0" width="80" height="260" fill="{_road}"/>
                    <rect x="0" y="90" width="340" height="80" fill="{_road}"/>
                
                    <!-- Road Markings -->
                    <line x1="170" y1="0" x2="170" y2="85" stroke="#475569" stroke-width="2" stroke-dasharray="6,6"/>
                    <line x1="170" y1="175" x2="170" y2="260" stroke="#475569" stroke-width="2" stroke-dasharray="6,6"/>
                    <line x1="0" y1="130" x2="125" y2="130" stroke="#475569" stroke-width="2" stroke-dasharray="6,6"/>
                    <line x1="215" y1="130" x2="340" y2="130" stroke="#475569" stroke-width="2" stroke-dasharray="6,6"/>
                
                    <!-- Junction Box -->
                    <rect x="130" y="90" width="80" height="80" fill="{_box}" stroke="{_stroke}" stroke-width="1"/>
                    <text x="170" y="135" fill="#64748b" font-size="12" font-weight="700" text-anchor="middle">NODE C</text>

                    <!-- North Approach -->
                    <circle cx="150" cy="70" r="10" fill="{ns_light_color}" style="box-shadow: {ns_light_glow}; filter: drop-shadow(0px 0px 6px {ns_light_color});"/>
                    <text x="170" y="24" fill="#94a3b8" font-size="11" font-weight="700" text-anchor="middle">NORTH (N2C)</text>
                    <rect x="140" y="32" width="60" height="20" rx="4" fill="{_pill}" stroke="{_stroke}"/>
                    <text x="170" y="46" fill="{_qtxt}" font-size="11" font-weight="700" text-anchor="middle">Q: {q_sumo.get('N', 0)} veh</text>

                    <!-- South Approach -->
                    <circle cx="190" cy="190" r="10" fill="{ns_light_color}" style="filter: drop-shadow(0px 0px 6px {ns_light_color});"/>
                    <text x="170" y="248" fill="#94a3b8" font-size="11" font-weight="700" text-anchor="middle">SOUTH (S2C)</text>
                    <rect x="140" y="214" width="60" height="20" rx="4" fill="{_pill}" stroke="{_stroke}"/>
                    <text x="170" y="228" fill="{_qtxt}" font-size="11" font-weight="700" text-anchor="middle">Q: {q_sumo.get('S', 0)} veh</text>

                    <!-- West Approach -->
                    <circle cx="110" cy="150" r="10" fill="{ew_light_color}" style="filter: drop-shadow(0px 0px 6px {ew_light_color});"/>
                    <text x="35" y="82" fill="#94a3b8" font-size="11" font-weight="700" text-anchor="middle">WEST (W2C)</text>
                    <rect x="8" y="140" width="55" height="20" rx="4" fill="{_pill}" stroke="{_stroke}"/>
                    <text x="35" y="154" fill="{_qtxt}" font-size="11" font-weight="700" text-anchor="middle">Q: {q_sumo.get('W', 0)} veh</text>

                    <!-- East Approach -->
                    <circle cx="230" cy="110" r="10" fill="{ew_light_color}" style="filter: drop-shadow(0px 0px 6px {ew_light_color});"/>
                    <text x="305" y="82" fill="#94a3b8" font-size="11" font-weight="700" text-anchor="middle">EAST (E2C)</text>
                    <rect x="278" y="100" width="55" height="20" rx="4" fill="{_pill}" stroke="{_stroke}"/>
                    <text x="305" y="114" fill="{_qtxt}" font-size="11" font-weight="700" text-anchor="middle">Q: {q_sumo.get('E', 0)} veh</text>
                </svg>
            </div>
            """)
            st.markdown(schematic_svg, unsafe_allow_html=True)

        # Executive KPI Summary Banner
        st.markdown("---")
        div_mae = telem.divergence_mae if telem else 0.0
        active_phase_name = "North-South" if (telem and telem.active_phase == 0) else "East-West"
        active_aspect_name = telem.active_aspect if telem else "GREEN"

        phase_abbrev = "NS" if (telem and telem.active_phase == 0) else "EW"
        render_executive_kpi_card_row([
            {
                "header": "Active Signal Aspect",
                "value": f"{phase_abbrev}-{active_aspect_name}",
                "delta": f"{active_phase_name.upper()} CORRIDOR",
                "delta_positive": (active_aspect_name == "GREEN"),
                "icon": None,
            },
            {
                "header": "Twin Divergence (ΔQ)",
                "value": f"{div_mae:.2f}",
                "delta": "CAMERA VS SUMO MAE",
                "delta_positive": (div_mae < 2.0),
                "icon": None,
            },
            {
                "header": "Accumulated Wait Time",
                "value": f"{telem.waiting_time_s:.0f}s" if telem else "0s",
                "delta": "TOTAL VEH-SECONDS",
                "delta_positive": True,
                "icon": None,
            },
            {
                "header": "Completed Throughput",
                "value": f"{telem.throughput} veh" if telem else "0 veh",
                "delta": "TRIPS DISCHARGED",
                "delta_positive": True,
                "icon": None,
            },
        ])

        # Rolling Timeline Chart
        if len(st.session_state["twin_history"]) < 2:
            st.caption("The queue timeline appears after two simulation steps.")
        else:
            st.markdown("##### Real-Time Perception vs. SUMO Queue Timeline")
            rows = []
            names = {"N": "North", "S": "South", "E": "East", "W": "West"}
            for h in st.session_state["twin_history"]:
                for k, name in names.items():
                    rows.append({"Time (s)": h["sim_time"], "Direction": name, "Source": "SUMO (halting veh)",
                                 "Queue": h["queues_sumo"].get(k, 0)})
                    rows.append({"Time (s)": h["sim_time"], "Direction": name, "Source": "Camera (PCU)",
                                 "Queue": h["queues_cam"].get(k, 0)})

            df_history = pd.DataFrame(rows)
            # colour = approach, dash = source, so each camera/SUMO pair is easy to compare
            chart_telem = (
                alt.Chart(df_history)
                .mark_line(interpolate="monotone", strokeWidth=2)
                .encode(
                    x=alt.X("Time (s):Q", title="Simulation Time (s)"),
                    y=alt.Y("Queue:Q", title="Halting Queue / PCU"),
                    color=alt.Color("Direction:N", scale=alt.Scale(domain=list(names.values()),
                                    range=["#2563eb", "#16a34a", "#ea580c", "#9333ea"])),
                    strokeDash=alt.StrokeDash("Source:N", scale=alt.Scale(
                        domain=["SUMO (halting veh)", "Camera (PCU)"], range=[[1, 0], [6, 4]])),
                    tooltip=["Time (s):Q", "Direction:N", "Source:N", "Queue:Q"],
                )
                .properties(height=260)
            )
            st.altair_chart(chart_telem, width="stretch")


    # ==============================================================================
    # TAB 2: INTERACTIVE POLICY PLAYGROUND
    # ==============================================================================

@st.cache_resource(show_spinner=False)
def _cached_ppo_controller() -> LivePPOController:
    return LivePPOController()


with tab_playground:
    st.subheader("Interactive Policy Sandbox: PPO vs. Classical Controllers")
    st.markdown(
        "Manipulate queue backlogs and signal elapsed timers using the tactile controls below. "
        "The system evaluates the exact same state simultaneously through the **trained PPO Neural Agent**, "
        "the **Rule-Based Actuated Controller**, and the **Pre-Timed Fixed-Time Controller**, "
        "revealing neural network confidence and rationale."
    )

    p_col1, p_col2 = st.columns([1, 1])

    with p_col1:
        st.markdown("##### 1. Approach Traffic Queues (Vehicles / PCU)")
        s_qn = st.slider("Northbound Queue (veh)", min_value=0, max_value=25, value=12, step=1, key="play_qn")
        s_qs = st.slider("Southbound Queue (veh)", min_value=0, max_value=25, value=10, step=1, key="play_qs")
        s_qe = st.slider("Eastbound Queue (veh)", min_value=0, max_value=25, value=2, step=1, key="play_qe")
        s_qw = st.slider("Westbound Queue (veh)", min_value=0, max_value=25, value=1, step=1, key="play_qw")

    with p_col2:
        st.markdown("##### 2. Signal Timing & Active Phase State")
        p_phase = st.radio(
            "Current Active Phase",
            [0, 1],
            format_func=lambda x: "Phase 0: North-South Green (Primary Corridor)" if x == 0 else "Phase 1: East-West Green (Cross Street)",
            key="play_phase",
        )
        s_elapsed = st.slider(
            "Elapsed Green Duration in Current Phase (seconds)",
            min_value=0.0,
            max_value=60.0,
            value=18.0,
            step=1.0,
            key="play_elapsed",
        )
        min_green_setting = st.number_input("Minimum Green Safety Limit (s)", min_value=5.0, max_value=20.0, value=10.0, step=1.0)

    # 6D State Vector Construction
    queues_map = {"N": float(s_qn), "S": float(s_qs), "E": float(s_qe), "W": float(s_qw)}
    obs_6d = assemble_observation(queues_map, active_phase=p_phase, elapsed_green=s_elapsed)

    st.markdown("##### Observation vectors ($s_t$)")
    _rich = assemble_rich_observation(queues_map, p_phase, s_elapsed, min_green=min_green_setting)
    st.markdown(
        sanitize_html(f"""
        <div style="background: {'#090e1a' if is_dark_mode() else '#f1f5f9'}; border: 1px solid {'rgba(0, 240, 255, 0.25)' if is_dark_mode() else '#cbd5e1'}; border-radius: 8px; padding: 12px; font-family: 'JetBrains Mono', Consolas, monospace; font-size: 0.88rem; color: {'#00f0ff' if is_dark_mode() else '#1d4ed8'};">
            <div style="opacity:0.75; font-size:0.75rem; margin-bottom:2px;">6 features (v1 layout, queues / 20, clipped)</div>
            [ Q_N={obs_6d[0]:.2f}, Q_S={obs_6d[1]:.2f}, Q_E={obs_6d[2]:.2f}, Q_W={obs_6d[3]:.2f}, Phase={obs_6d[4]:.0f}, Green_Ratio={obs_6d[5]:.2f} ]
            <div style="opacity:0.75; font-size:0.75rem; margin:8px 0 2px 0;">12 features used by PPO v2 (log1p(n)/log1p(500); counts = queue when only queues are measured; backlog 0 for a camera)</div>
            [ q={", ".join(f"{v:.2f}" for v in _rich[:4])} | n={", ".join(f"{v:.2f}" for v in _rich[4:8])} | backlog={_rich[8]:.2f}, phase={_rich[9]:.0f}, green={_rich[10]:.2f}, can_switch={_rich[11]:.0f} ]
        </div>
        """),
        unsafe_allow_html=True,
    )

    st.markdown("##### Multi-Controller Real-Time Arbitration Matrix")
    d_col1, d_col2, d_col3 = st.columns(3)

    # The playground calls the SAME controller classes the SUMO benchmark evaluates
    # (src/rl/controllers.py) through a tiny stand-in for the environment.
    from types import SimpleNamespace

    from src.rl.controllers import ActuatedController, FixedTimeController

    _q = np.array([s_qn, s_qs, s_qe, s_qw], dtype=float)
    _env = SimpleNamespace(green_elapsed=s_elapsed, phase=p_phase, raw_queues=lambda: _q)
    _fixed = FixedTimeController()
    _rule = ActuatedController(min_green=min_green_setting)

    # 1. Fixed-Time Evaluation
    fixed_act = _fixed.act(_env)
    fixed_badge = "SWITCH PHASE" if fixed_act == 1 else "HOLD GREEN"
    fixed_bg = "#fffbeb" if fixed_act == 1 else "#ecfdf5"
    fixed_fg = "#b45309" if fixed_act == 1 else "#047857"
    fixed_bd = "#fde68a" if fixed_act == 1 else "#a7f3d0"
    fixed_rat = (f"Elapsed {s_elapsed:.1f}s >= {_fixed.green:.1f}s fixed green" if fixed_act == 1
                 else f"Holding green ({s_elapsed:.1f}s < {_fixed.green:.1f}s fixed green)")

    t_eval = get_theme_tokens()
    with d_col1:
        st.markdown(
            sanitize_html(f"""
            <div style="background: {t_eval['card_bg']}; border: {t_eval['card_border']}; border-radius: 12px; padding: 16px; min-height: 220px; box-shadow: {t_eval['card_shadow']};">
                <div style="font-size: 0.72rem; font-weight: 700; color: {t_eval['text_muted']}; text-transform: uppercase;">1. Fixed-Time Baseline</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: {t_eval['title_color']}; margin-top: 4px;">Pre-Timed Plan</div>
                <div style="margin: 12px 0;">
                    <span style="background: {fixed_bg}; color: {fixed_fg}; border: 1px solid {fixed_bd}; padding: 4px 10px; border-radius: 6px; font-weight: 700; font-size: 0.85rem;">
                        {fixed_badge}
                    </span>
                </div>
                <div style="font-size: 0.8rem; color: {t_eval['text_muted']}; line-height: 1.5; margin-top: 10px;">
                    <b>Rationale:</b> {fixed_rat}
                </div>
                <div style="font-size: 0.72rem; color: {t_eval['text_muted']}; margin-top: 8px;">
                    Confidence: 100% (Deterministic)
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    # 2. Rule-Based Actuated Evaluation
    curr_q = (s_qn + s_qs) if p_phase == 0 else (s_qe + s_qw)
    other_q = (s_qe + s_qw) if p_phase == 0 else (s_qn + s_qs)
    act_act = _rule.act(_env)
    # rationale mirrors ActuatedController's rule order: min green, max green, margin
    if s_elapsed < _rule.min_green:
        act_rat = f"Clamped by Min-Green ({s_elapsed:.1f}s < {_rule.min_green:.1f}s)"
    elif s_elapsed >= _rule.max_green:
        act_rat = f"Max-Green limit reached ({s_elapsed:.1f}s ≥ {_rule.max_green:.1f}s)"
    elif act_act == 1:
        act_rat = f"Cross queue exceeds active by {other_q - curr_q:.0f} veh (margin ≥ {_rule.margin:.1f})"
    else:
        act_rat = f"Active corridor dominant ({curr_q:.0f} veh vs cross {other_q:.0f} veh)"

    act_badge = "SWITCH PHASE" if act_act == 1 else "HOLD GREEN"
    act_bg = "#fffbeb" if act_act == 1 else "#ecfdf5"
    act_fg = "#b45309" if act_act == 1 else "#047857"
    act_bd = "#fde68a" if act_act == 1 else "#a7f3d0"

    with d_col2:
        st.markdown(
            sanitize_html(f"""
            <div style="background: {t_eval['card_bg']}; border: {t_eval['card_border']}; border-radius: 12px; padding: 16px; min-height: 220px; box-shadow: {t_eval['card_shadow']};">
                <div style="font-size: 0.72rem; font-weight: 700; color: {t_eval['text_muted']}; text-transform: uppercase;">2. Rule-Based Actuator</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: {t_eval['title_color']}; margin-top: 4px;">Dynamic Gap/Max</div>
                <div style="margin: 12px 0;">
                    <span style="background: {act_bg}; color: {act_fg}; border: 1px solid {act_bd}; padding: 4px 10px; border-radius: 6px; font-weight: 700; font-size: 0.85rem;">
                        {act_badge}
                    </span>
                </div>
                <div style="font-size: 0.8rem; color: {t_eval['text_muted']}; line-height: 1.5; margin-top: 10px;">
                    <b>Rationale:</b> {act_rat}
                </div>
                <div style="font-size: 0.72rem; color: {t_eval['text_muted']}; margin-top: 8px;">
                    Margin Threshold: {_rule.margin:.1f} veh
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    # 3. PPO Neural Agent Evaluation
    ppo_controller = _cached_ppo_controller()  # loaded once, not on every slider move
    # v2 sees unclipped, log-scaled queues (12 features); v1 the 6-feature vector
    ppo_obs = (assemble_rich_observation(queues_map, p_phase, s_elapsed, min_green=min_green_setting)
               if ppo_controller.obs_dim == RICH_OBS_DIM else obs_6d)
    ppo_act, ppo_conf, ppo_probs = ppo_controller.predict(ppo_obs)
    # If the weights failed to load, LivePPOController falls back to a queue heuristic:
    # say so instead of presenting it as the neural network.
    who = (f"PPO neural network {ppo_controller.version}" if ppo_controller.is_available
           else "Heuristic fallback (PPO weights NOT loaded)")

    # Check min-green clamp for PPO
    if ppo_act == 1 and s_elapsed < min_green_setting:
        final_ppo_act = 0
        ppo_rat = f"PPO suggested Switch ({ppo_conf*100:.1f}%), but NEMA Min-Green clamped to Hold ({s_elapsed:.1f}s < {min_green_setting:.1f}s)"
    elif ppo_act == 1:
        final_ppo_act = 1
        ppo_rat = f"{who} predicts phase switch (confidence {ppo_conf*100:.1f}%) to alleviate backlog"
    else:
        final_ppo_act = 0
        ppo_rat = f"{who} predicts hold green (confidence {ppo_conf*100:.1f}%) to maximize throughput"

    ppo_badge = "SWITCH PHASE" if final_ppo_act == 1 else "HOLD GREEN"
    ppo_bg = "#fffbeb" if final_ppo_act == 1 else "#ecfdf5"
    ppo_fg = "#b45309" if final_ppo_act == 1 else "#047857"
    ppo_bd = "#fde68a" if final_ppo_act == 1 else "#a7f3d0"

    with d_col3:
        st.markdown(
            sanitize_html(f"""
            <div style="background: {t_eval['card_bg']}; border: 1.5px solid {'#3b82f6' if not is_dark_mode() else '#60a5fa'}; border-radius: 12px; padding: 16px; min-height: 220px; box-shadow: {t_eval['card_shadow']};">
                <div style="font-size: 0.72rem; font-weight: 700; color: {'#1d4ed8' if not is_dark_mode() else '#60a5fa'}; text-transform: uppercase;">3. Neural PPO Agent</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: {t_eval['title_color']}; margin-top: 4px;">Deep Actor-Critic</div>
                <div style="margin: 12px 0;">
                    <span style="background: {ppo_bg}; color: {ppo_fg}; border: 1px solid {ppo_bd}; padding: 4px 10px; border-radius: 6px; font-weight: 700; font-size: 0.85rem;">
                        {ppo_badge}
                    </span>
                </div>
                <div style="font-size: 0.8rem; color: {t_eval['text_muted']}; line-height: 1.5; margin-top: 10px;">
                    <b>Rationale:</b> {ppo_rat}
                </div>
                <div style="font-size: 0.74rem; color: {'#1d4ed8' if not is_dark_mode() else '#60a5fa'}; margin-top: 8px;">
                    Policy Confidence: <b>{ppo_conf*100:.1f}%</b> [Hold: {ppo_probs[0]*100:.1f}% | Switch: {ppo_probs[1]*100:.1f}%]
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )


# ==============================================================================
# TAB 3: EMPIRICAL BENCHMARKS
# ==============================================================================
with tab_benchmarks:
    st.subheader("Micro-Simulation Benchmarks (SUMO)")
    st.markdown(
        "Paired-seed comparison: every controller runs on the same random demand per seed. "
        "**Delay = SUMO `timeLoss + departDelay` over every generated vehicle, including unfinished "
        "ones**, so a controller cannot look better by holding vehicles outside the network. "
        "Produced by `scripts/evaluate_controllers.py`; nothing on this tab is hand-entered."
    )

    def _load_benchmarks() -> dict | None:
        p = config.FIGURES_DIR / "rl_comparison.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    bench_data = _load_benchmarks()
    _bench_file = config.FIGURES_DIR / "rl_comparison.json"
    _bench_date = (datetime.fromtimestamp(_bench_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
                   if _bench_file.exists() else "n/a")

    if bench_data and "paired_vs_fixed_time" in bench_data:
        def _table_df(rows: list[dict]) -> pd.DataFrame:
            return pd.DataFrame([
                {
                    "Controller": r["controller"],
                    "Mean Delay (s/veh)": round(r["mean_delay_s"], 1),
                    "Finished (veh)": round(r["finished"]),
                    "Unfinished (veh)": round(r["unfinished"]),
                    "Avg Queue (veh)": round(r["avg_queue"], 1),
                }
                for r in rows
            ])

        n_seeds = len(bench_data.get("seeds", []))
        b_c1, b_c2 = st.columns(2)
        with b_c1:
            st.markdown(f"##### Normal Demand ({n_seeds} seeds)")
            st.dataframe(_table_df(bench_data["normal"]), width="stretch", hide_index=True)
        with b_c2:
            st.markdown(f"##### Unbalanced Stress Demand ({n_seeds} seeds)")
            st.dataframe(_table_df(bench_data["stress"]), width="stretch", hide_index=True)
        _seeds = bench_data.get("seeds", [])
        st.caption(
            f"Run {_bench_date} · test seeds {_seeds[0]}-{_seeds[-1]} (never used for training or model selection) · "
            f"{bench_data.get('duration_s', 0):.0f} s per run · metric: {bench_data.get('delay_metric', 'n/a')}"
            if _seeds else "Seeds not recorded in this benchmark file."
        )

        def _kpi(scenario: str, controller: str) -> dict:
            c = bench_data["paired_vs_fixed_time"][scenario].get(controller)
            if c is None:
                return {"header": f"{controller} ({scenario})", "value": "n/a", "delta": "not evaluated",
                        "delta_positive": False, "icon": "•"}
            lo, hi = c["ci95_abs"]
            significant = lo > 0 or hi < 0  # CI of the paired reduction excludes 0
            better = c["pct_reduction"] > 0
            # short value (it is shown in a large font); the verdict goes in the delta line
            verdict = ("significantly lower delay" if significant and better else
                       "significantly higher delay" if significant else "not significant")
            return {
                "header": f"{controller} · {scenario}",
                "value": f"{-c['pct_reduction']:+.1f}% delay",
                "delta": f"{verdict} · 95% CI [{lo:.1f}, {hi:.1f}] s",
                "delta_positive": better and significant,
                "icon": "⚡" if (better and significant) else ("⚠" if significant else "≈"),
                "icon_bg": "rgba(0, 240, 255, 0.12)",
                "icon_color": "#00f0ff",
            }

        compared = [c for c in ("PPO v2", "PPO", "Rule-Based")
                    if c in bench_data["paired_vs_fixed_time"]["normal"]]
        render_executive_kpi_card_row([_kpi(scen, c) for c in compared for scen in ("normal", "stress")])

        chart_path = config.FIGURES_DIR / "rl_comparison.png"
        if chart_path.exists():
            st.image(str(chart_path), caption="Mean delay per vehicle (95% CI error bars)", width="stretch")

        st.markdown("---")
        st.markdown("##### Municipal Audit Report")
        st.caption("2-page PDF with clearance intervals, PCU breakdown and the measured benchmarks above.")

        from src.reports.audit_report import MunicipalAuditData, generate_municipal_pdf_report

        by_name = {r["controller"]: r["mean_delay_s"] for r in bench_data.get("normal", [])}
        ppo_name = next((c for c in ("PPO v2", "PPO") if c in by_name), None)  # newest agent evaluated
        if ppo_name and {"Fixed-Time", "Rule-Based"} <= by_name.keys():
            audit_data = MunicipalAuditData(
                intersection_name="Central Junction (Node C)",
                controller_mode=f"{ppo_name} (PPO actor-critic)",
                fixed_delay_s=float(by_name["Fixed-Time"]),
                actuated_delay_s=float(by_name["Rule-Based"]),
                ppo_delay_s=float(by_name[ppo_name]),
                delay_source=f"SUMO, {n_seeds} paired seeds, normal demand",
            )
            pdf_bytes = generate_municipal_pdf_report(audit_data)
            st.download_button(
                "📑 Export Municipal Audit Report (PDF)",
                data=pdf_bytes,
                file_name="official_municipal_its_audit.pdf",
                mime="application/pdf",
                key="dl_municipal_audit_pdf",
                type="primary",
            )
        else:
            st.info("The audit report needs Fixed-Time, Rule-Based and a PPO agent in the benchmark file.")
    else:
        st.info("No current benchmark. Run `python scripts/evaluate_controllers.py --episodes 10`.")

with tab_replay:
    from app.components.replay import render_replay

    st.subheader("Fixed-Time vs Rule-Based vs PPO v2, same traffic")
    render_replay(dark=is_dark_mode())

show_disclaimer()
