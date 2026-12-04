"""Page 2 - Signal Plan: baseline vs adaptive optimization with delay metrics."""

from __future__ import annotations

from typing import Any

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

import pandas as pd
import streamlit as st

from app.components import charts
from app.components.cards import (
    render_executive_kpi_card_row,
    render_signal_light_widget,
    show_disclaimer,
)
from app.components.state import get_intersection, init_state
from app.components.theme import (
    apply_theme,
    get_theme_tokens,
    render_breadcrumb,
    render_header,
    sanitize_html,
)
from app.utils import delay_records, plan_csv, plan_pdf, plan_records
from src.decision.dual_regime import OptimizationRegime
from src.decision.intersection import FixedPlan
from src.inference.analyze_video import plan_from_counts

init_state()
apply_theme()

# Top Breadcrumb & Console Header (Image 1 style)
render_breadcrumb("OPERATIONS > SIGNAL TIMING OPTIMIZER")
render_header(
    title="Signal Timing Plan & Delay Benchmarks",
    subtitle="Comparative delay analysis: Fixed-time baseline vs. Dual-Regime adaptive allocation",
    chips=[
        ("OPTIMIZER: DUAL-REGIME", "chip-green"),
        ("DELAY MODEL: WEBSTER THREE-TERM", "chip-blue"),
    ],
)

t = get_theme_tokens()

counts = st.session_state.get("counts")
if counts is None:
    st.markdown(sanitize_html(f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 26px; text-align: center; margin: 16px 0 24px 0; box-shadow: {t['card_shadow']};">
        <div style="font-size: 1.25rem; font-weight: 700; color: {t['title_color']}; margin-bottom: 8px;">Explore Adaptive Signal Timing Optimization</div>
        <div style="font-size: 0.9rem; color: {t['text_muted']}; max-width: 620px; margin: 0 auto 20px auto; line-height: 1.5;">
            Compare pre-timed municipal baseline signal plans against our dual-regime adaptive controller.
            Inspect Webster three-term delay models, PCU saturation curves, and real-time green allocations.
        </div>
    </div>
    """), unsafe_allow_html=True)

    c_btn1, c_btn2, c_btn3 = st.columns([1, 2, 1])
    with c_btn2:
        if st.button("Load synthetic demo counts (not measured data)", type="primary", width="stretch"):
            from app.components import video
            from app.components.roi_editor import default_rois
            rois = default_rois()
            syn_counts, syn_keyframes = video.run_synthetic(rois)
            st.session_state["counts"] = syn_counts
            st.session_state["keyframes"] = syn_keyframes
            st.rerun()
        if st.button("← Go to 01 · Video Analysis", width="stretch"):
            st.switch_page("studios/1_Intersection_Analysis.py")
    st.stop()

intersection = get_intersection(st.session_state["intersection_path"])

st.subheader("Timing Parameters")
p1, p2, p3 = st.columns([1, 1, 1])
window = p1.number_input(
    "Aggregation Window (s)",
    min_value=10.0,
    value=float(round(counts.duration_s)) if counts.duration_s > 0 else 60.0,
    step=10.0,
)
_cfg_plan = intersection.fixed_plan
fixed_cycle = p2.number_input("Fixed Baseline Cycle (s)", min_value=30.0,
                              value=float(_cfg_plan.cycle) if _cfg_plan else 90.0, step=5.0)
if _cfg_plan is not None and abs(fixed_cycle - _cfg_plan.cycle) < 1e-9:
    # same baseline as Studio 01: the intersection's configured fixed-time plan
    fixed_plan = _cfg_plan
    p3.caption("Baseline = this intersection's configured fixed-time plan (as in Studio 01): "
               + ", ".join(f"{k} {v:.0f} s" for k, v in _cfg_plan.green.items()) + ". Change the cycle to use an even split.")
else:
    # the cycle also contains lost time (clearance), so greens are (C - L) / n, not C / n
    fixed_green = {phase.id: (fixed_cycle - intersection.total_lost_time) / len(intersection.phases)
                   for phase in intersection.phases}
    fixed_plan = FixedPlan(cycle=fixed_cycle, green=fixed_green)
    p3.caption("Fixed plan divides the cycle minus lost time evenly across phases.")

try:
    plan, comparison, flows = plan_from_counts(
        counts, intersection, window_s=window, fixed_plan=fixed_plan
    )
except Exception as exc:  # noqa: BLE001
    st.error(f"Could not compute plan: {exc}")
    st.stop()

st.session_state["plan"] = plan
st.session_state["comparison"] = comparison
st.session_state["flows"] = flows

if hasattr(plan, "regime"):
    if plan.regime == OptimizationRegime.UNDERSATURATED_WEBSTER:
        st.success(f"**{plan.regime.value}** — {plan.regime_rationale}")
    elif plan.regime == OptimizationRegime.NEAR_CAPACITY:
        st.warning(f"**{plan.regime.value}** — {plan.regime_rationale}")
    else:
        st.error(f"**{plan.regime.value}** — {plan.regime_rationale}")
elif plan.oversaturated:
    st.warning(
        "Intersection is oversaturated (Y >= 1): maximum practical cycle is enforced as safety bound."
    )

st.divider()

# Executive KPI Stat Tiles
render_executive_kpi_card_row([
    {
        "header": "Critical Flow Ratio Y",
        "value": f"{plan.critical_flow_ratio:.3f}",
        "delta": "SUM (v_i / s_i)",
        "delta_positive": plan.critical_flow_ratio < 0.85,
        "icon": None,
    },
    {
        "header": "Optimized Cycle",
        "value": f"{plan.cycle:.1f} s",
        "delta": "WEBSTER OPTIMUM",
        "delta_positive": True,
        "icon": None,
    },
    {
        "header": "Fixed Baseline Delay",
        "value": f"{comparison.fixed_avg_delay:.2f} s",
        "delta": "UNTIMED REFERENCE",
        "delta_positive": False,
        "icon": None,
    },
    {
        "header": "Adaptive Delay",
        "value": f"{comparison.optimized_avg_delay:.2f} s",
        "delta": f"-{comparison.improvement_s:.2f}s ({comparison.reduction_pct:.1f}%)",
        "delta_positive": True,
        "icon": None,
    },
])

render_signal_light_widget(plan, intersection)

with st.expander("How this plan was computed (Webster 1958, with this clip's numbers)", expanded=False):
    L = plan.lost_time
    Y = plan.critical_flow_ratio
    st.latex(r"Y = \sum_i y_i = \sum_i \frac{q_i}{s_i} = " + f"{Y:.3f}")
    if Y < 1.0:
        c_raw = (1.5 * L + 5.0) / (1.0 - Y)
        st.latex(r"C_0 = \frac{1.5L + 5}{1 - Y} = \frac{1.5 \times " + f"{L:.0f} + 5" + r"}{1 - " + f"{Y:.3f}" + "} = "
                 + f"{c_raw:.1f}" + r"\ \text{s}")
    else:
        st.latex(r"Y \geq 1:\ \text{no finite optimum, the cycle is held at } C_{max}")
    st.latex(r"C = \text{clamp}(C_0) = " + f"{plan.cycle:.1f}" + r"\ \text{s}, \quad C - L = "
             + f"{plan.cycle - L:.1f}" + r"\ \text{s of green}")
    for pid, g in plan.green.items():
        y_i = flows.get(pid, 0.0) / intersection.approach_for_phase(pid).saturation_flow
        st.latex(r"g_{" + pid + r"} = \frac{y_{" + pid + r"}}{Y}(C - L) = \frac{" + f"{y_i:.3f}" + "}{" + f"{Y:.3f}"
                 + r"} \times " + f"{plan.cycle - L:.1f}" + r" \approx " + f"{g:.1f}" + r"\ \text{s}")
    st.caption("Greens are then kept within the minimum and maximum green (bounded allocation), so they can "
               "differ slightly from the plain proportional split.")

st.divider()

# Allocation & Delay Reduction Tabs
tab_alloc, tab_delay, tab_congestion = st.tabs([
    "Green Allocation Table",
    "Delay Comparison Chart",
    "Approach Congestion Index",
])

with tab_alloc:
    plan_df = pd.DataFrame(plan_records(plan, intersection))
    plan_df["share_%"] = (plan_df["green_s"] / plan.cycle * 100).round(1)
    st.dataframe(plan_df, width="stretch", hide_index=True)

    c_dl1, c_dl2, c_dl3 = st.columns(3)
    with c_dl1:
        st.download_button(
            "Download Signal Plan (CSV)",
            plan_csv(plan, intersection).encode("utf-8"),
            file_name="signal_plan.csv",
            mime="text/csv",
            key="dl_plan",
        )
    with c_dl2:
        st.download_button(
            "Download Plan & Delay Report (PDF)",
            plan_pdf(plan, comparison, intersection, counts=counts),
            file_name="signal_plan.pdf",
            mime="application/pdf",
            key="dl_plan_pdf",
        )
    with c_dl3:
        from src.reports.audit_report import MunicipalAuditData, generate_municipal_pdf_report

        app_vols: dict[str, dict[str, Any]] = {}
        src_counts = getattr(counts, "approach_counts", None) or getattr(counts, "counts_by_approach", None) or {}
        pcu_map = getattr(counts, "pcu_by_approach", {}) or {}
        for a, c_dict in src_counts.items():
            c_dict_clean = dict(c_dict) if isinstance(c_dict, dict) else {}
            pcu_val = pcu_map.get(a, 0.0) if pcu_map else sum(c_dict_clean.values())
            app_vols[a] = c_dict_clean
            app_vols[a]["total_pcu"] = pcu_val

        muni_data = MunicipalAuditData(
            intersection_name=intersection.name,
            cycle_length_s=plan.cycle,
            phase_greens_s={f"Phase {pid}": g for pid, g in plan.green.items()},
            critical_flow_ratio_y=plan.critical_flow_ratio,
            regime_name=getattr(plan, "regime_rationale", "Undersaturated Webster"),
            fixed_delay_s=comparison.fixed_avg_delay,
            webster_delay_s=comparison.optimized_avg_delay,
            delay_source="Webster 1958 delay model",
            approach_volumes=app_vols if app_vols else None,
        )
        st.download_button(
            "Municipal Audit Report (PDF)",
            generate_municipal_pdf_report(muni_data),
            file_name="official_municipal_audit_report.pdf",
            mime="application/pdf",
            key="dl_muni_audit_pdf",
            type="primary",
        )

with tab_delay:
    st.altair_chart(charts.delay_chart(comparison, intersection), width="stretch")
    delay_df = pd.DataFrame(delay_records(comparison))
    st.dataframe(delay_df, width="stretch", hide_index=True)
    st.markdown("#### Webster Delay-vs-Cycle Objective Space")
    st.caption("Convex delay trajectory illustrating aggregate delay d(C) as a function of cycle length, highlighting the global Webster optimum C₀.")
    st.altair_chart(charts.webster_delay_curve(plan, intersection, flows), width="stretch")

with tab_congestion:
    approach_flow = {a: pcu * 3600.0 / window for a, pcu in counts.pcu_by_approach.items()}
    st.dataframe(
        pd.DataFrame(charts.congestion_rows(approach_flow, intersection)),
        width="stretch",
        hide_index=True,
    )

show_disclaimer()
