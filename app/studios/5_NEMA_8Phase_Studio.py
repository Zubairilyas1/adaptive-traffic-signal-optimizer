"""Page 5 - NEMA TS2 Dual-Ring 8-Phase Studio & Actuation Visualizer."""

from __future__ import annotations


try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

import pandas as pd
import streamlit as st

from app.components.state import init_state
from app.components.theme import (
    is_dark_mode,
    apply_theme,
    get_theme_tokens,
    render_breadcrumb,
    render_header,
    render_kpi_grid,
    sanitize_html,
)
from src.decision.nema_dual_ring import NEMAPhase, PhaseInterval, RingBarrierStage
from src.reports.audit_report import MunicipalAuditData, generate_municipal_pdf_report
from src.rl.nema_agent import NEMADualRingAgent
from src.sumo.nema_network import build_nema_tls_state_string


def _ring_sequence(ring: str, before: list[str], after: list[str]) -> None:
    """Ring phase order as chips that never break inside a label."""
    chip = lambda t: (f'<span style="white-space:nowrap; font-family:JetBrains Mono,monospace; font-size:0.78rem; '
                      f'padding:1px 6px; border-radius:4px; background:rgba(59,130,246,0.12); '
                      f'color:{"#93c5fd" if is_dark_mode() else "#1d4ed8"};">{t}</span>')
    arrow = " &rarr; "
    html = (f'<div style="line-height:2.0; font-size:0.9rem;"><b>{ring} sequence:</b> '
            + arrow.join(chip(t) for t in before)
            + ' <span style="white-space:nowrap; font-weight:700;">&#10074;&#10074; BARRIER &#10074;&#10074;</span> '
            + arrow.join(chip(t) for t in after) + "</div>")
    st.markdown(html, unsafe_allow_html=True)

def _ring_barrier_svg(h: dict) -> str:
    """NEMA ring-and-barrier diagram: 2 rings x 4 phases, barrier between the stages,
    the active phase of each ring coloured by its interval."""
    dark = is_dark_mode()
    fg, muted, box, edge = (("#f1f5f9", "#94a3b8", "#1f2937", "#334155") if dark
                            else ("#0f172a", "#475569", "#f1f5f9", "#cbd5e1"))
    colour = {"GREEN": "#10b981", "YELLOW_CHANGE": "#f59e0b", "ALL_RED_CLEARANCE": "#ef4444", "RED_HOLD": "#ef4444"}
    active = {int(h["ring1_phase"].split("_")[0][1:]): h["ring1_interval"],
              int(h["ring2_phase"].split("_")[0][1:]): h["ring2_interval"]}
    words = {"NB": "NB", "SB": "SB", "EB": "EB", "WB": "WB", "THROUGH": "thru", "LEFT": "left"}
    from src.decision.nema_dual_ring import NEMAPhase as _P
    label = {ph.value: " ".join(words.get(w, w) for w in ph.name.split("_")[1:]) for ph in _P}
    cells = []
    for ring, phases, y in ((1, (1, 2, 3, 4), 34), (2, (5, 6, 7, 8), 96)):
        cells.append(f'<text x="8" y="{y + 28}" fill="{muted}" font-size="12" font-weight="700">Ring {ring}</text>')
        for k, ph in enumerate(phases):
            x = 70 + k * 120 + (20 if k >= 2 else 0)
            fill = colour.get(active.get(ph, ""), box)
            txt = "#ffffff" if ph in active else fg
            cells.append(f'<rect x="{x}" y="{y}" width="110" height="46" rx="8" fill="{fill}" stroke="{edge}"/>'
                         f'<text x="{x + 55}" y="{y + 20}" fill="{txt}" font-size="13" font-weight="700" text-anchor="middle">P{ph}</text>'
                         f'<text x="{x + 55}" y="{y + 37}" fill="{txt}" font-size="11" text-anchor="middle">{label[ph]}</text>')
    stage = "Stage 1 (N-S)" if "1" in str(h.get("current_stage", "")) else "Stage 2 (E-W)"
    return f"""
<div style="margin: 8px 0 14px 0;">
<svg viewBox="0 0 560 160" style="width: 100%; max-width: 640px;">
  <text x="70" y="20" fill="{muted}" font-size="11">Stage 1: north-south</text>
  <text x="330" y="20" fill="{muted}" font-size="11">Stage 2: east-west</text>
  {''.join(cells)}
  <line x1="315" y1="26" x2="315" y2="150" stroke="{fg}" stroke-width="3" stroke-dasharray="6 4"/>
  <text x="318" y="156" fill="{muted}" font-size="10">barrier</text>
</svg>
<div style="font-size: 0.75rem; color: {muted};">Active: {stage}. Green / yellow / red = the interval each ring is in; both rings cross the barrier together.</div>
</div>"""


def _readable(phase) -> str:
    """P2_NB_THROUGH -> 'Northbound through' (the raw enum name was shown on screen)."""
    words = {"NB": "Northbound", "SB": "Southbound", "EB": "Eastbound", "WB": "Westbound",
             "THROUGH": "through", "LEFT": "left"}
    return " ".join(words.get(w, w.title()) for w in phase.name.split("_")[1:])


DEFAULT_HEADWAY_S = 1.8  # one default for every tab (Step used 2.0, the Demand tab 1.8)

init_state()
st.session_state.setdefault("nema_headway", {p.value: DEFAULT_HEADWAY_S for p in NEMAPhase})
apply_theme()

render_breadcrumb("OPERATIONS > NEMA TS2 DUAL-RING STUDIO")
render_header(
    title="NEMA TS2 Dual-Ring 8-Phase Controller Studio",
    subtitle="Commercial-grade municipal dual-ring barrier actuation with dedicated protected left-turn movements and emergency preemption.",
    badge_label="NEMA TS2 STANDARD",
    badge_color="blue",
)

# ---------------------------------------------------------------------------
# Session State Initialization for NEMA Controller
# ---------------------------------------------------------------------------
if "nema_agent" not in st.session_state:
    st.session_state["nema_agent"] = NEMADualRingAgent(policy_mode="max_pressure")
    st.session_state["nema_history"] = []
    st.session_state["nema_sim_time"] = 0.0

agent: NEMADualRingAgent = st.session_state["nema_agent"]

# ---------------------------------------------------------------------------
# Top Executive Metrics Row (Responsive Auto-Fit Grid)
# ---------------------------------------------------------------------------
curr_dec = agent.controller
stage_label = "Stage 1 (N-S)" if curr_dec.current_stage == RingBarrierStage.STAGE_1_MAJOR_NS else "Stage 2 (E-W)"

render_kpi_grid([
    {
        "label": "Barrier Stage",
        "value": stage_label,
        "delta": "Coordinated" if curr_dec.ring1_phase in (2, 4) else "Protected Lefts",
        "delta_positive": True,
        "icon": None,
    },
    {
        "label": "Ring 1 Active Movement",
        "value": f"Phase {curr_dec.ring1_phase.value} · {curr_dec.ring1_interval.value}",
        "delta": f"{curr_dec.ring1_elapsed_s:.1f}s Elapsed",
        "delta_positive": True,
        "icon": None,
    },
    {
        "label": "Ring 2 Active Movement",
        "value": f"Phase {curr_dec.ring2_phase.value} · {curr_dec.ring2_interval.value}",
        "delta": f"{curr_dec.ring2_elapsed_s:.1f}s Elapsed",
        "delta_positive": True,
        "icon": None,
    },
    {
        "label": "Barrier Synchronization",
        "value": "Holding at Barrier" if curr_dec.ring1_interval == PhaseInterval.RED_HOLD or curr_dec.ring2_interval == PhaseInterval.RED_HOLD else "Concurrent Flow",
        "delta": "Zero-Conflict Lock",
        "delta_positive": True,
        "icon": None,
    },
])

st.markdown("---")

# ---------------------------------------------------------------------------
# Main Tabs: 1. Dual-Ring Visualizer | 2. Demand Injector | 3. Signal Matrix & PDF
# ---------------------------------------------------------------------------
tab_viz, tab_demand, tab_matrix = st.tabs([
    "Dual-Ring Visualizer & Actuator",
    "Demand Simulator & Preemption",
    "12-Link SUMO Matrix & Audit Report",
])

# ---------------------------------------------------------------------------
# TAB 1: Dual-Ring Visualizer
# ---------------------------------------------------------------------------
with tab_viz:
    active_preempt = st.session_state.get("nema_preemption")
    if active_preempt is not None:
        st.error(
            f"🚨 **EMERGENCY PREEMPTION ENGAGED FOR PHASE {active_preempt}** — Non-priority phases held at all-red clearance."
        )
    st.markdown("### NEMA TS 2 Dual-Ring Barrier State Machine")
    st.caption("Parallel rings execute independently within each stage, but must cross the barrier simultaneously to guarantee zero conflicting movements.")

    col_r1, col_bar, col_r2 = st.columns([5, 1, 5])

    def _interval_color(interval: PhaseInterval) -> str:
        if interval == PhaseInterval.GREEN:
            return "#10b981"
        elif interval == PhaseInterval.YELLOW_CHANGE:
            return "#f59e0b"
        elif interval == PhaseInterval.ALL_RED_CLEARANCE:
            return "#ef4444"
        else:
            return "#64748b"

    with col_r1:
        st.markdown("#### Ring 1 (Top)")
        p1 = curr_dec.ring1_phase
        int1 = curr_dec.ring1_interval
        cfg1 = curr_dec.configs[p1]
        c1 = _interval_color(int1)

        t_nema = get_theme_tokens()
        st.markdown(sanitize_html(f"""
        <div style="background: {t_nema['card_bg']}; border: {t_nema['card_border']}; border-radius: 12px; padding: 18px; margin-bottom: 12px; box-shadow: {t_nema['card_shadow']};">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 1.15rem; font-weight: 700; color: {t_nema['title_color']};">Phase {p1.value}: {_readable(p1)}</span>
                <span style="background: {c1}; color: #000; font-weight: 700; padding: 4px 10px; border-radius: 6px; font-size: 0.8rem; letter-spacing: 0.04em;">{int1.value}</span>
            </div>
            <p style="color: {t_nema['text_muted']}; font-size: 0.88rem; margin-top: 8px;">
                Elapsed: <b style="color: {t_nema['title_color']};">{curr_dec.ring1_elapsed_s:.1f}s</b> / Min: {cfg1.min_green_s}s / Max: {cfg1.max_green_s}s
            </p>
            <div style="background: {t_nema['subtle_bg']}; height: 6px; border-radius: 3px; overflow: hidden; margin-top: 8px;">
                <div style="background: {c1}; width: {min(100.0, (curr_dec.ring1_elapsed_s / cfg1.max_green_s) * 100):.1f}%; height: 100%; border-radius: 3px;"></div>
            </div>
        </div>
        """), unsafe_allow_html=True)

        _ring_sequence("Ring 1", ["Phase 1 (SB Left)", "Phase 2 (NB Thru)"], ["Phase 3 (WB Left)", "Phase 4 (EB Thru)"])

    with col_bar:
        locked = (curr_dec.ring1_interval == PhaseInterval.RED_HOLD
                  or curr_dec.ring2_interval == PhaseInterval.RED_HOLD)
        # text colour per theme: the pale tints were unreadable on the light background
        if locked:
            fg = "#fca5a5" if is_dark_mode() else "#b91c1c"
            badge_html = f"""<div style="background: rgba(239, 68, 68, 0.12); border: 1px solid rgba(239, 68, 68, 0.35); border-radius: 8px; padding: 12px 6px; text-align: center; color: {fg}; font-size: 0.75rem; font-weight: 700; line-height: 1.4;">BARRIER<br>LOCKED</div>"""
        else:
            fg = "#6ee7b7" if is_dark_mode() else "#047857"
            badge_html = f"""<div style="background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 8px; padding: 12px 6px; text-align: center; color: {fg}; font-size: 0.75rem; font-weight: 700; line-height: 1.4;">STAGE<br>ACTIVE</div>"""
        st.markdown(sanitize_html(f"""
        <div style="text-align: center; padding-top: 36px;">
            {badge_html}
        </div>
        """), unsafe_allow_html=True)

    with col_r2:
        st.markdown("#### Ring 2 (Bottom)")
        p2 = curr_dec.ring2_phase
        int2 = curr_dec.ring2_interval
        cfg2 = curr_dec.configs[p2]
        c2 = _interval_color(int2)

        st.markdown(sanitize_html(f"""
        <div style="background: {t_nema['card_bg']}; border: {t_nema['card_border']}; border-radius: 12px; padding: 18px; margin-bottom: 12px; box-shadow: {t_nema['card_shadow']};">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 1.15rem; font-weight: 700; color: {t_nema['title_color']};">Phase {p2.value}: {_readable(p2)}</span>
                <span style="background: {c2}; color: #000; font-weight: 700; padding: 4px 10px; border-radius: 6px; font-size: 0.8rem; letter-spacing: 0.04em;">{int2.value}</span>
            </div>
            <p style="color: {t_nema['text_muted']}; font-size: 0.88rem; margin-top: 8px;">
                Elapsed: <b style="color: {t_nema['title_color']};">{curr_dec.ring2_elapsed_s:.1f}s</b> / Min: {cfg2.min_green_s}s / Max: {cfg2.max_green_s}s
            </p>
            <div style="background: {t_nema['subtle_bg']}; height: 6px; border-radius: 3px; overflow: hidden; margin-top: 8px;">
                <div style="background: {c2}; width: {min(100.0, (curr_dec.ring2_elapsed_s / cfg2.max_green_s) * 100):.1f}%; height: 100%; border-radius: 3px;"></div>
            </div>
        </div>
        """), unsafe_allow_html=True)

        _ring_sequence("Ring 2", ["Phase 5 (NB Left)", "Phase 6 (SB Thru)"], ["Phase 7 (EB Left)", "Phase 8 (WB Thru)"])

    st.markdown("---")

    # Step Execution Controls
    def _nema_step(n: int = 1) -> None:
        """Advance the dual-ring agent n seconds with the current demand (shared by
        the buttons and auto-play)."""
        q_m = st.session_state.get("nema_queues", {p: 15.0 for p in NEMAPhase})
        pcu = st.session_state.get("nema_pcu", {p: 10.0 for p in NEMAPhase})
        hway = st.session_state["nema_headway"]
        preempt = st.session_state.get("nema_preemption", None)
        for _ in range(n):
            dec = st.session_state["nema_agent"].step(
                dt=1.0, queues_m=q_m, pcu_counts=pcu, headways=hway, preemption_call=preempt)
            st.session_state["nema_sim_time"] += 1.0
            st.session_state["nema_history"].append(dec.to_dict())

    from app.components.autoplay import autoplay

    autoplay("Auto-play (1 s per tick)", "nema_auto", lambda: _nema_step(1))
    c_ctrl1, c_ctrl2, c_ctrl3, c_ctrl4 = st.columns([2, 2, 2, 2])

    with c_ctrl1:
        if st.button("Step (1.0s)", width="stretch"):
            _nema_step(1)
            st.rerun()

    with c_ctrl2:
        if st.button("Fast-Forward (10s)", width="stretch"):
            _nema_step(10)
            st.rerun()

    with c_ctrl3:
        if st.button("Reset Simulation State", width="stretch"):
            st.session_state["nema_agent"] = NEMADualRingAgent(policy_mode="max_pressure")
            st.session_state["nema_history"] = []
            st.session_state["nema_sim_time"] = 0.0
            st.session_state["nema_preemption"] = None
            st.rerun()

    with c_ctrl4:
        st.info(f"Sim Time: **{st.session_state['nema_sim_time']:.0f}s** | Steps: **{len(st.session_state['nema_history'])}**")

    # Ring-and-barrier diagram of the current state (animates with auto-play)
    if st.session_state["nema_history"]:
        st.markdown(_ring_barrier_svg(st.session_state["nema_history"][-1]), unsafe_allow_html=True)

    # Recent Telemetry Log Table
    if st.session_state["nema_history"]:
        st.markdown("#### Live Closed-Loop Decision Log")
        # A readable step-by-step log instead of every raw field of the decision record
        hist = st.session_state["nema_history"][-8:]
        start_step = len(st.session_state["nema_history"]) - len(hist) + 1
        _iv = {"GREEN": "green", "YELLOW_CHANGE": "yellow", "ALL_RED_CLEARANCE": "all-red", "RED_HOLD": "red (barrier)"}
        df_hist = pd.DataFrame([{
            "Step": start_step + k,
            "Ring 1": f"{h['ring1_phase'].split('_')[0]} {_iv.get(h['ring1_interval'], h['ring1_interval'])} ({h['ring1_elapsed_s']:.0f}s)",
            "Ring 2": f"{h['ring2_phase'].split('_')[0]} {_iv.get(h['ring2_interval'], h['ring2_interval'])} ({h['ring2_elapsed_s']:.0f}s)",
            "Agent action": h["action_name"] + (" (safety-masked)" if h.get("action_masked") else ""),
            "Why": h["rationale"],
            "Preemption": h.get("active_preemption") or "-",
        } for k, h in enumerate(hist)])
        st.dataframe(df_hist, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# TAB 2: Demand Injector & Preemption
# ---------------------------------------------------------------------------
with tab_demand:
    active_preempt = st.session_state.get("nema_preemption")
    if active_preempt is not None:
        st.error(
            f"🚨 **EMERGENCY PREEMPTION ACTIVE — PHASE {active_preempt} SEIZED** | "
            "Normal barrier dual-ring progression is suppressed. Transit/Emergency vehicle has full priority clearance."
        )
    st.markdown("### 8-Movement Traffic Demand & Queue Simulator")
    st.caption("Adjust real-time queues and vehicle arrivals across all 8 standard NEMA movements to test dynamic gap-out and barrier coordination.")

    c_d1, c_d2 = st.columns(2)

    if "nema_queues" not in st.session_state:
        st.session_state["nema_queues"] = {p: 15.0 for p in NEMAPhase}
    if "nema_pcu" not in st.session_state:
        st.session_state["nema_pcu"] = {p: 10.0 for p in NEMAPhase}
    pass  # nema_headway is initialised once at the top of the page

    with c_d1:
        st.markdown("#### Stage 1 Movements: Major Street (North-South)")
        q1 = st.slider("Phase 1: SB Left Queue (meters)", 0.0, 80.0, 15.0, key="slider_q1")
        q2 = st.slider("Phase 2: NB Through Queue (meters)", 0.0, 100.0, 35.0, key="slider_q2")
        q5 = st.slider("Phase 5: NB Left Queue (meters)", 0.0, 80.0, 12.0, key="slider_q5")
        q6 = st.slider("Phase 6: SB Through Queue (meters)", 0.0, 100.0, 30.0, key="slider_q6")

        st.session_state["nema_queues"][NEMAPhase.P1_SB_LEFT] = q1
        st.session_state["nema_queues"][NEMAPhase.P2_NB_THROUGH] = q2
        st.session_state["nema_queues"][NEMAPhase.P5_NB_LEFT] = q5
        st.session_state["nema_queues"][NEMAPhase.P6_SB_THROUGH] = q6

    with c_d2:
        st.markdown("#### Stage 2 Movements: Minor Street (East-West)")
        q3 = st.slider("Phase 3: WB Left Queue (meters)", 0.0, 80.0, 10.0, key="slider_q3")
        q4 = st.slider("Phase 4: EB Through Queue (meters)", 0.0, 80.0, 20.0, key="slider_q4")
        q7 = st.slider("Phase 7: EB Left Queue (meters)", 0.0, 80.0, 8.0, key="slider_q7")
        q8 = st.slider("Phase 8: WB Through Queue (meters)", 0.0, 80.0, 18.0, key="slider_q8")

        st.session_state["nema_queues"][NEMAPhase.P3_WB_LEFT] = q3
        st.session_state["nema_queues"][NEMAPhase.P4_EB_THROUGH] = q4
        st.session_state["nema_queues"][NEMAPhase.P7_EB_LEFT] = q7
        st.session_state["nema_queues"][NEMAPhase.P8_WB_THROUGH] = q8

    st.markdown("---")
    st.markdown("### Emergency Vehicle Preemption Priority Dispatcher")
    st.caption("Instantly seizes control from standard actuation, expediting clearance to open a safe green wave corridor.")

    c_pre1, c_pre2, c_pre3 = st.columns([3, 2, 2])

    with c_pre1:
        target_p = st.selectbox(
            "Select Emergency Approach Corridor:",
            [
                (NEMAPhase.P3_WB_LEFT.value, "Phase 3: Westbound Left-Turn Corridor"),
                (NEMAPhase.P4_EB_THROUGH.value, "Phase 4: Eastbound Arterial Through"),
                (NEMAPhase.P2_NB_THROUGH.value, "Phase 2: Northbound Arterial Through"),
                (NEMAPhase.P1_SB_LEFT.value, "Phase 1: Southbound Left-Turn Corridor"),
            ],
            format_func=lambda x: x[1],
        )

    with c_pre2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Dispatch Preemption Clearance", type="primary", width="stretch"):
            st.session_state["nema_preemption"] = target_p[0]
            st.toast(f"Preemption Priority Called for Phase {target_p[0]}!")
            st.rerun()

    with c_pre3:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Clear Preemption", width="stretch"):
            st.session_state["nema_preemption"] = None
            st.toast("Preemption cleared. Resuming normal dual-ring actuation.")
            st.rerun()

# ---------------------------------------------------------------------------
# TAB 3: 12-Link SUMO Signal Matrix & Municipal Audit PDF
# ---------------------------------------------------------------------------
with tab_matrix:
    st.markdown("### 12-Link Microscopic SUMO Signal State Matrix")
    st.caption("Shows the instantaneous signal aspect applied across all 12 junction turning links in the microscopic SUMO simulator.")

    tls_str = build_nema_tls_state_string(
        ring1_phase=curr_dec.ring1_phase,
        ring1_interval=curr_dec.ring1_interval,
        ring2_phase=curr_dec.ring2_phase,
        ring2_interval=curr_dec.ring2_interval,
    )

    cols_grid = st.columns(6)
    link_names = [
        "Link 0: N2C Right (P2)", "Link 1: N2C Thru (P2)", "Link 2: N2C Left (P5)",
        "Link 3: S2C Right (P6)", "Link 4: S2C Thru (P6)", "Link 5: S2C Left (P1)",
        "Link 6: E2C Right (P4)", "Link 7: E2C Thru (P4)", "Link 8: E2C Left (P7)",
        "Link 9: W2C Right (P8)", "Link 10: W2C Thru (P8)", "Link 11: W2C Left (P3)",
    ]

    t_link = get_theme_tokens()
    for idx, (ch, name) in enumerate(zip(tls_str, link_names)):
        col = cols_grid[idx % 6]
        bg_col = "#22c55e" if ch == "G" else ("#eab308" if ch == "y" else "#ef4444")
        col.markdown(sanitize_html(f"""
        <div style="background: {t_link['card_bg']}; border: {t_link['card_border']}; border-radius: 8px; padding: 10px; text-align: center; margin-bottom: 8px; box-shadow: {t_link['card_shadow']};">
            <div style="font-size: 0.75rem; color: {t_link['text_muted']}; height: 32px; overflow: hidden;">{name}</div>
            <div style="background: {bg_col}; color: #000; font-weight: 700; font-size: 1.25rem; border-radius: 4px; margin-top: 4px;">{ch}</div>
        </div>
        """), unsafe_allow_html=True)

    st.markdown(f"**SUMO Signal String (12 Links):** `{tls_str}`")

    st.markdown("---")
    st.markdown("### Official Municipal Traffic Engineering Audit Report (PDF)")
    st.caption("Export a PDF summary of the current NEMA TS2 dual-ring state and ITE clearance intervals.")

    if st.button("Generate Municipal Audit Report (PDF)", width="stretch"):
        muni_data = MunicipalAuditData(
            intersection_name="Central Arterial Junction (NEMA TS2 8-Phase)",
            controller_mode=f"NEMA TS2 Dual-Ring Actuated ({stage_label})",
            regime_name="NEMA TS2 actuated (no fixed cycle)",
            phase_greens_s={
                f"Ring 1 P{curr_dec.ring1_phase.value} elapsed": curr_dec.ring1_elapsed_s,
                f"Ring 2 P{curr_dec.ring2_phase.value} elapsed": curr_dec.ring2_elapsed_s,
            },
            metric_queues_m={
                f"P{p.value}": float(q)
                for p, q in st.session_state.get("nema_queues", {}).items()
            },
        )
        pdf_bytes = generate_municipal_pdf_report(muni_data)
        st.download_button(
            label="Download Official PDF Timing Sheet",
            data=pdf_bytes,
            file_name="NEMA_TS2_Dual_Ring_Traffic_Audit.pdf",
            mime="application/pdf",
            width="stretch",
        )
