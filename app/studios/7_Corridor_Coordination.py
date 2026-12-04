"""Page 7 - Multi-Intersection Arterial Corridor Green-Wave Coordination Studio."""

from __future__ import annotations

import json

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

import matplotlib.pyplot as plt
import matplotlib.patches as patches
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
from src import config
from src.decision.corridor_coordinator import CorridorCoordinator, CorridorTelemetry
from src.decision.nema_dual_ring import NEMAPhase
from src.sumo.corridor_network import ArterialCorridorConfig

init_state()
apply_theme()

render_breadcrumb("OPERATIONS > ARTERIAL CORRIDOR COORDINATION")
render_header(
    title="Arterial Corridor Green-Wave Coordination Studio",
    subtitle="Multi-intersection synchronization with Robertson's platoon dispersion, dynamic offset tuning, and continuous green-wave progression.",
    badge_label="CORRIDOR GREEN-WAVE",
    badge_color="blue",
)

# ---------------------------------------------------------------------------
# Sidebar: Corridor Configuration & Time Stepper
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Corridor Geometry & Design")

    prog_speed_kmh = st.slider(
        "Progression Speed (km/h)",
        min_value=30.0,
        max_value=60.0,
        value=45.0,
        step=5.0,
        help="Design speed for arterial green-wave progression (45 km/h = 12.5 m/s).",
    )

    common_cycle_s = st.slider(
        "Common Cycle Length (s)",
        min_value=75.0,
        max_value=120.0,
        value=90.0,
        step=5.0,
        help="Synchronized cycle time shared across all intersections in the arterial corridor.",
    )

    d12_m = st.slider("Spacing J1 -> J2 (m)", min_value=300.0, max_value=600.0, value=400.0, step=25.0)
    d23_m = st.slider("Spacing J2 -> J3 (m)", min_value=300.0, max_value=600.0, value=450.0, step=25.0)

    st.markdown("---")
    st.markdown("### Progression Stepper")
    col_s1, col_s2, col_s3 = st.columns(3)
    step_1s = col_s1.button("+1s", width="stretch")
    step_5s = col_s2.button("+5s", width="stretch")
    reset_btn = col_s3.button("Reset", width="stretch")

# ---------------------------------------------------------------------------
# Session State Management
# ---------------------------------------------------------------------------
cfg = ArterialCorridorConfig(
    d12_m=float(d12_m),
    d23_m=float(d23_m),
    progression_speed_kmh=float(prog_speed_kmh),
    common_cycle_s=float(common_cycle_s),
)

if (
    "corridor_coordinator" not in st.session_state
    or reset_btn
    # any geometry change needs new offsets (the spacing sliders used to do nothing)
    or st.session_state.get("last_corridor_cfg") != (common_cycle_s, prog_speed_kmh, d12_m, d23_m)
):
    st.session_state["corridor_coordinator"] = CorridorCoordinator(config=cfg)
    st.session_state["last_corridor_cfg"] = (common_cycle_s, prog_speed_kmh, d12_m, d23_m)
    st.session_state["corridor_queues"] = {"J1": 0.0, "J2": 0.0, "J3": 0.0}

coordinator: CorridorCoordinator = st.session_state["corridor_coordinator"]

with st.sidebar:
    from app.components.autoplay import autoplay

    autoplay("Auto-play (1 s per tick)", "corridor_auto",
             lambda: coordinator.step(dt=1.0, junction_queues_m=st.session_state["corridor_queues"]))

# Advance time step
dt_advance = 0.0
if step_1s:
    dt_advance = 1.0
elif step_5s:
    dt_advance = 5.0

if dt_advance > 0.0:
    coordinator.step(
        dt=dt_advance,
        junction_queues_m=st.session_state["corridor_queues"],
    )

telem: CorridorTelemetry = coordinator.step(
    dt=0.0,
    junction_queues_m=st.session_state["corridor_queues"],
)

# ---------------------------------------------------------------------------
# Top Executive Corridor KPI Metrics (Responsive Auto-Fit Grid)
# ---------------------------------------------------------------------------
def _corridor_seeds() -> int:
    try:
        from src.reports import verified_results as vr

        return vr.corridor_headline()["n_seeds"]
    except Exception:  # noqa: BLE001
        return 0


render_kpi_grid([
    {
        "label": "Common Cycle",
        "value": f"{telem.common_cycle_s:.0f}s",
        "delta": f"Cycle Pos: {telem.cycle_elapsed_s:.1f}s",
        "delta_positive": True,
        "icon": None,
    },
    {
        "label": "Progression Speed",
        "value": f"{telem.progression_speed_kmh:.0f} km/h",
        "delta": f"{telem.progression_speed_kmh / 3.6:.1f} m/s design speed",
        "delta_positive": True,
        "icon": None,
    },
    {
        "label": "Bandwidth Efficiency",
        "value": f"{telem.bandwidth_efficiency_pct:.1f}%",
        "delta": f"{telem.green_bandwidth_s:.1f}s Green Window",
        "delta_positive": True,
        "icon": None,
    },
    {
        "label": "Arrivals on Green",
        "value": f"{telem.arrivals_on_green_pct:.1f}%",
        "delta": "Robertson dispersion prediction",
        "delta_positive": True,
        "icon": None,
    },
    {
        "label": "Stops Reduction (SUMO)",
        "value": "Not measured" if telem.stops_avoided_pct is None else f"{telem.stops_avoided_pct:.1f}%",
        "delta": "Run scripts/run_corridor_experiment.py" if telem.stops_avoided_pct is None
        else f"SB, {_corridor_seeds()} paired seeds vs simultaneous offsets",
        "delta_positive": telem.stops_avoided_pct is not None,
        "icon": None,
    },
    {
        "label": "Travel Time Reduction (SUMO)",
        "value": "Not measured" if telem.delay_reduction_pct is None else f"{telem.delay_reduction_pct:.1f}%",
        "delta": "Run scripts/run_corridor_experiment.py" if telem.delay_reduction_pct is None
        else f"SB, {_corridor_seeds()} paired seeds vs simultaneous offsets",
        "delta_positive": telem.delay_reduction_pct is not None,
        "icon": None,
    },
])

st.markdown("---")

# ---------------------------------------------------------------------------
# Main Tabs: 1. Time-Space Diagram | 2. Preemption & Queues | 3. Benchmarks
# ---------------------------------------------------------------------------
tab_tsd, tab_preempt, tab_audit = st.tabs([
    "Time-Space Diagram & Green Wave",
    "Corridor Preemption & Queue Clearance",
    "Arterial Performance Audit",
])

# ---------------------------------------------------------------------------
# TAB 1: Time-Space Diagram
# ---------------------------------------------------------------------------
with tab_tsd:
    st.markdown("### Time-Space Diagram (TSD) & Progression Bandwidth")
    st.caption("Visualizes distance vs. time. The shaded green bands represent the coordinated Green Wave trajectory through which platoons traverse without stopping.")

    with st.expander("Try your own offsets (what-if)", expanded=False):
        ideal = coordinator._calculate_ideal_offsets()
        c_cyc = coordinator.common_cycle_s
        o_cols = st.columns(len(coordinator.junction_specs))
        user = {}
        for col, j in zip(o_cols, coordinator.junction_specs):
            user[j.junction_id] = col.slider(f"{j.junction_id} offset (s)", 0.0, float(c_cyc), float(ideal[j.junction_id]),
                                             1.0, key=f"whatif_{j.junction_id}")
        bw_u, bw_i = coordinator.progression_bandwidth_s(user), coordinator.progression_bandwidth_s(ideal)
        aog_u, aog_i = coordinator.predicted_arrivals_on_green_pct(user), coordinator.predicted_arrivals_on_green_pct(ideal)
        m1, m2 = st.columns(2)
        m1.metric("Bandwidth (your offsets)", f"{bw_u:.1f} s", f"{bw_u - bw_i:+.1f} s vs green wave")
        m2.metric("Arrivals on green (predicted)", f"{aog_u:.1f} %", f"{aog_u - aog_i:+.1f} pp vs green wave")
        a1, a2 = st.columns(2)
        if a1.button("Apply to diagram & simulation", width="stretch"):
            coordinator.theoretical_offsets.update(user)
            coordinator.effective_offsets.update(user)
            st.rerun()
        if a2.button("Reset to green-wave offsets", width="stretch"):
            coordinator.theoretical_offsets.update(ideal)
            coordinator.effective_offsets.update(ideal)
            st.rerun()

    try:
        # Determine dynamic theme colors
        dark = is_dark_mode()
        fig_face = "#0d1424" if dark else "#ffffff"
        ax_face = "#080c14" if dark else "#f8fafc"
        text_primary = "#f1f5f9" if dark else "#0f172a"
        text_muted = "#94a3b8" if dark else "#475569"
        grid_col = (1.0, 1.0, 1.0, 0.08) if dark else "#e2e8f0"  # matplotlib rejects CSS rgba() strings
        curr_time_col = "#00f0ff" if dark else "#0f172a"

        # Generate Matplotlib Time-Space Diagram
        fig, ax = plt.subplots(figsize=(12, 5.5), facecolor=fig_face)
        ax.set_facecolor(ax_face)

        # Time span: 2 full cycles (e.g. 180s)
        total_time_span = telem.common_cycle_s * 2.0
        c_s = telem.common_cycle_s
        # Arterial signal timing drawn from the coordinator's own plan (the same
        # plan the SUMO corridor experiment measured): arterial green, ITE yellow,
        # all-red, then red for the cross-street phases.
        plan = coordinator._plan_intervals()
        aspect_colour = {"GREEN": "#10b981", "YELLOW_CHANGE": "#f59e0b"}

        junctions = coordinator.junction_specs
        j_coords = {j.junction_id: j.y_pos for j in junctions}
        j_names = {j.junction_id: f"{j.name} ({j.junction_id})" for j in junctions}

        for jid, y_coord in j_coords.items():
            eff_offset = coordinator.effective_offsets[jid]
            for cycle_idx in range(-1, 3):
                cycle_start = cycle_idx * c_s + eff_offset
                seg_start = cycle_start
                for seg_end, p1, _p2, interval, _stage in plan:
                    a, b = seg_start, cycle_start + seg_end
                    seg_start = b
                    arterial = p1.value == 2  # P2/P6 = arterial through phases
                    colour = aspect_colour.get(interval.value, "#ef4444") if arterial else "#ef4444"
                    lo, hi = max(0.0, a), min(total_time_span, b)
                    if hi > lo:
                        ax.add_patch(patches.Rectangle((lo, y_coord - 25), hi - lo, 50, color=colour, alpha=0.9))

        # Draw Southbound Progression Trajectory Bands (J1 -> J2 -> J3)
        # y = y1 - v * (t - t0) => t = t0 + (y1 - y) / v
        y_top = j_coords["J1"]
        y_bot = j_coords["J3"]
        delta_y = y_top - y_bot
        travel_time_total = delta_y / coordinator.prog_speed_mps

        for cycle_idx in range(2):
            t0 = coordinator.effective_offsets["J1"] + cycle_idx * c_s
            # Green wave leading edge and trailing edge
            t_lead_top = t0
            t_lead_bot = t0 + travel_time_total
            t_trail_top = t0 + telem.green_bandwidth_s  # band width = computed progression bandwidth
            t_trail_bot = t_trail_top + travel_time_total

            # Draw shaded progression bandwidth polygon
            polygon_pts = [
                (t_lead_top, y_top),
                (t_trail_top, y_top),
                (t_trail_bot, y_bot),
                (t_lead_bot, y_bot),
            ]
            poly = patches.Polygon(polygon_pts, closed=True, color="#10b981", alpha=0.2, hatch="//")
            ax.add_patch(poly)

            # Draw vehicle trajectory slope line
            ax.plot([t_lead_top, t_lead_bot], [y_top, y_bot], color="#38bdf8", linestyle="--", linewidth=2.0)

        # Current Simulation Time Vertical Line
        curr_t_mod = telem.corridor_time_s % total_time_span
        ax.axvline(curr_t_mod, color=curr_time_col, linestyle="-", linewidth=2.5, alpha=0.9, label=f"Current Time: {telem.corridor_time_s:.1f}s")

        # Styling
        ax.set_xlim(0, total_time_span)
        ax.set_ylim(-100, y_top + 100)
        ax.set_yticks([j_coords["J3"], j_coords["J2"], j_coords["J1"]])
        ax.set_yticklabels([j_names["J3"], j_names["J2"], j_names["J1"]], color=text_primary, fontsize=11, fontweight="bold")
        ax.set_xlabel("Corridor Time (seconds) — 2 Synchronized Cycles", color=text_muted, fontsize=11, fontweight="bold")
        ax.set_ylabel("Arterial Distance (meters)", color=text_muted, fontsize=11, fontweight="bold")
        ax.tick_params(colors=text_muted, labelsize=10)
        ax.grid(True, color=grid_col, linestyle=":", alpha=0.8)
        for spine in ax.spines.values():
            spine.set_color(grid_col)

        fig.patch.set_facecolor(fig_face)
        st.pyplot(fig)
        plt.close(fig)
    except Exception as err:
        st.warning(f"Time-Space Diagram visualization standby: {err}")

    st.markdown("#### Synchronized Corridor Junction Status")
    c1, c2, c3 = st.columns(3)

    t_junc = get_theme_tokens()
    for idx, (col, j) in enumerate(zip([c1, c2, c3], junctions)):
        status = telem.junctions[j.junction_id]
        with col:
            coord_badge = "ARTERIAL GREEN" if status.is_coordinated_green else "CROSS / CLEARING"
            badge_border = ("#10b981" if is_dark_mode() else "#059669") if status.is_coordinated_green else t_junc["card_border"]
            accent_color = ("#34d399" if is_dark_mode() else "#047857") if status.is_coordinated_green else ("#f87171" if is_dark_mode() else "#b91c1c")

            st.markdown(sanitize_html(f"""
            <div style="background: {t_junc['card_bg']}; border: 1.5px solid {badge_border}; border-radius: 12px; padding: 18px; box-shadow: {t_junc['card_shadow']};">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-weight: 700; color: {t_junc['title_color']}; font-size: 1.05rem;">{j.name}</span>
                    <span style="color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'}; font-weight: 700; background: {t_junc['subtle_bg']}; border: {t_junc['subtle_border']}; border-radius: 6px; padding: 2px 8px; font-size: 0.75rem;">{j.junction_id}</span>
                </div>
                <div style="margin-top: 10px; font-size: 0.85rem; color: {t_junc['text_muted']}; line-height: 1.55;">
                    Progression Offset: <b style="color: {t_junc['title_color']};">{status.offset_s:.1f}s</b> (Eff: <b style="color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'};">{status.effective_offset_s:.1f}s</b>)<br>
                    Ring 1 Phase: <b style="color: {t_junc['title_color']};">P{status.ring1_phase}</b> [{status.ring1_interval}] ({status.ring1_elapsed_s:.1f}s)<br>
                    Ring 2 Phase: <b style="color: {t_junc['title_color']};">P{status.ring2_phase}</b> [{status.ring2_interval}] ({status.ring2_elapsed_s:.1f}s)<br>
                    Waiting Queue: <b style="color: {'#fbbf24' if is_dark_mode() else '#b45309'};">{status.queue_m:.1f}m</b>
                </div>
                <div style="margin-top: 12px; font-weight: 700; color: {accent_color}; font-size: 0.82rem; letter-spacing: 0.04em;">
                    {coord_badge}
                </div>
            </div>
            """), unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# TAB 2: Corridor Preemption & Queue Clearance
# ---------------------------------------------------------------------------
with tab_preempt:
    st.markdown("### Corridor-Wide Emergency Preemption & Queue Clearance")
    st.caption("Coordinates green wave priority for emergency vehicles and automatically advances downstream offsets to flush stopped queues prior to platoon arrival.")

    col_p1, col_p2 = st.columns([5, 5])

    with col_p1:
        st.markdown("#### Multi-Junction Preemption Priority Wave")
        if telem.corridor_preemption_active:
            st.error("CORRIDOR EMERGENCY WAVE ACTIVE: Sequential preemption wave clearing Southbound arterial corridor (J1 ➔ J2 ➔ J3)!")
            if st.button("Clear Corridor Preemption", type="primary", width="stretch"):
                coordinator.clear_corridor_preemption()
                st.toast("Corridor preemption cleared.")
                st.rerun()
        else:
            st.success("Corridor Preemption Standby: Coordinated dual-ring green waves operating normally.")
            if st.button("Dispatch Southbound Emergency Wave", width="stretch"):
                coordinator.trigger_corridor_preemption(NEMAPhase.P6_SB_THROUGH)
                st.toast("Southbound preemption wave dispatched.")
                st.rerun()

        _v = coordinator.ambulance_speed_mps
        _lines, _cum = [], 0.0
        for _i, _j in enumerate(coordinator.junction_specs):
            if _i > 0:
                _cum += coordinator.junction_specs[_i - 1].distance_to_next_m
            _lines.append(f"- **{_j.name} ({_j.junction_id}):** preemption call at **+{_cum / _v:.1f} s** "
                          f"({_cum:.0f} m at {_v * 3.6:.0f} km/h); clearance starts 4 s before arrival.")
        st.markdown("**Preemption Wave Mechanics** (computed from the corridor geometry):" + chr(10) + chr(10).join(_lines))

    with col_p2:
        st.markdown(r"#### Dynamic Queue Clearance Offset Adjustment ($\theta_j^*$)")
        st.caption("When residual queues form downstream, the offset decrements: $\\theta_j^* = \\theta_j - \\frac{Q_j \\cdot h_{\\text{sat}}}{3600}$.")

        q_j1 = st.slider("Junction 1 Queue (m)", min_value=0.0, max_value=80.0, value=float(st.session_state["corridor_queues"]["J1"]), step=5.0)
        q_j2 = st.slider("Junction 2 Queue (m)", min_value=0.0, max_value=80.0, value=float(st.session_state["corridor_queues"]["J2"]), step=5.0)
        q_j3 = st.slider("Junction 3 Queue (m)", min_value=0.0, max_value=80.0, value=float(st.session_state["corridor_queues"]["J3"]), step=5.0)

        st.session_state["corridor_queues"] = {"J1": q_j1, "J2": q_j2, "J3": q_j3}

        # Display offset adjustment table
        q_data = []
        for jid in ["J1", "J2", "J3"]:
            ideal = coordinator.theoretical_offsets[jid]
            eff = coordinator.effective_offsets[jid]
            adj = coordinator.compute_queue_clearance_adjustment(jid, st.session_state["corridor_queues"][jid])
            q_data.append({
                "Junction": jid,
                "Queue (m)": st.session_state["corridor_queues"][jid],
                "Ideal Offset (θ)": f"{ideal:.1f}s",
                "Clearance Lead Time (Δθ)": f"-{adj:.1f}s",
                "Effective Offset (θ*)": f"{eff:.1f}s",
            })
        st.dataframe(pd.DataFrame(q_data), width="stretch")

# ---------------------------------------------------------------------------
# TAB 3: Municipal Arterial Performance Audit
# ---------------------------------------------------------------------------
with tab_audit:
    st.markdown("### Measured Corridor Benchmark (SUMO)")
    st.caption(
        f"3-junction, {ArterialCorridorConfig().d12_m + ArterialCorridorConfig().d23_m:.0f} m arterial in SUMO "
        "(default spacing; the sliders above do not change this recorded benchmark). "
        "Each offset plan runs on identical Bernoulli demand "
        "(paired seeds). Produced by `scripts/run_corridor_experiment.py`; nothing here is hand-entered."
    )

    corridor_path = config.ROOT / "reports" / "corridor_results.json"
    if not corridor_path.exists():
        st.warning("Corridor experiment not run yet. Run `.venv/Scripts/python scripts/run_corridor_experiment.py`.")
    else:
        corridor = json.loads(corridor_path.read_text(encoding="utf-8"))
        regime_labels = {
            "design": "Design demand (v/c ≈ 0.76)",
            "oversaturated": "Oversaturated (v/c ≈ 1.8)",
        }
        regime = st.radio(
            "Demand regime",
            list(corridor["scenarios"].keys()),
            format_func=lambda k: regime_labels.get(k, k),
            horizontal=True,
            key="corridor_regime",
        )
        sc = corridor["scenarios"][regime]
        comp = sc["comparisons"]
        sb = comp["green_wave_vs_simultaneous_SB"]

        b1, b2, b3 = st.columns(3)
        b1.metric("SB Travel Time", f"{sb['travel_time_s']['treatment_mean']:.0f} s",
                  f"{-sb['travel_time_s']['pct_reduction']:.1f}% vs uncoordinated", delta_color="inverse")
        b2.metric("SB Stops / Vehicle", f"{sb['stops_per_veh']['treatment_mean']:.2f}",
                  f"{-sb['stops_per_veh']['pct_reduction']:.1f}% vs uncoordinated", delta_color="inverse")
        b3.metric("Arterial v/c", f"{sc['v_over_c']:.2f}",
                  f"{sc['arterial_vph']:.0f} veh/h on 1 through lane", delta_color="off")

        rows = []
        for key, metrics in comp.items():
            baseline, direction = key.replace("green_wave_vs_", "").rsplit("_", 1)
            for metric, r in metrics.items():
                lo, hi = r["ci95_abs"]
                rows.append({
                    "Direction": direction,
                    "Baseline": baseline,
                    "Metric": metric,
                    "Baseline mean": round(r["baseline_mean"], 2),
                    "Green wave mean": round(r["treatment_mean"], 2),
                    "Reduction %": round(r["pct_reduction"], 1),
                    "95% CI (abs)": f"[{lo:.2f}, {hi:.2f}]",
                })
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        st.caption(f"Seeds: {sc['seeds']}. Offsets (s): {corridor['green_wave_offsets_s']}.")

        st.info(
            "**Defense takeaway:** a one-way green wave cuts southbound stops and travel time "
            "with tight confidence intervals, but the opposite direction gets no comparable "
            "benefit (it can even stop more than with random offsets). That is the classic "
            "two-way progression trade-off: with 400 m / 450 m spacing and a 90 s cycle, both "
            "directions cannot share one band. Under oversaturation the gains shrink because "
            "standing queues, not offsets, dominate delay."
        )

    st.markdown("---")
    t_thesis = get_theme_tokens()
    st.markdown(sanitize_html(f"""
    <div style="background: {t_thesis['card_bg']}; border: {t_thesis['card_border']}; border-radius: 12px; padding: 22px 26px; margin: 18px 0; box-shadow: {t_thesis['card_shadow']};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <div style="font-size: 1.25rem; font-weight: 700; color: {t_thesis['title_color']};">Official Master Engineering Defense Thesis</div>
            <span style="background: {t_thesis['subtle_bg']}; color: {'#60a5fa' if is_dark_mode() else '#1d4ed8'}; border: {t_thesis['subtle_border']}; padding: 4px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; letter-spacing: 0.04em;">PDF</span>
        </div>
        <div style="font-size: 0.92rem; color: {t_thesis['text_muted']}; line-height: 1.5; margin-bottom: 6px;">
            Project thesis: Webster timing, PCU weighting (literature vs SUMO-calibrated factors), IPM homography, NEMA dual ring, ITE clearance, Robertson platoon dispersion (1969), and the measured SUMO results with 95% confidence intervals. All numbers are generated from reports/results_summary.json.
        </div>
    </div>
    """), unsafe_allow_html=True)

    thesis_pdf_path = config.ROOT / "reports" / "OptiFlow_Master_Engineering_Thesis.pdf"
    if not thesis_pdf_path.exists():
        from src.reports.master_thesis_pdf import generate_master_thesis_pdf
        with st.spinner("Building the thesis PDF ..."):
            generate_master_thesis_pdf(thesis_pdf_path)

    if thesis_pdf_path.exists():
        with open(thesis_pdf_path, "rb") as f:
            pdf_bytes = f.read()
        st.download_button(
            label="Download Project Thesis (PDF)",
            data=pdf_bytes,
            file_name="OptiFlow_Master_Engineering_Thesis.pdf",
            mime="application/pdf",
            width="stretch",
            type="primary",
        )
