"""Small UI helpers: metric cards, engineering disclaimer, signal visualizer.

Follows Swiss-precision industrial design standards with MUTCD compliant palettes.
"""

from __future__ import annotations

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

import pandas as pd
import streamlit as st

from app.components.theme import sanitize_html


DISCLAIMER_TEXT = (
    "Research prototype for autonomous signal timing estimation. "
    "All real-world deployments require validation and review by a licensed municipal traffic engineer."
)


def show_disclaimer() -> None:
    """Render a clean, professional engineering advisory notice in the footer."""
    html = sanitize_html(f"""
    <div style="margin-top: 2.5rem; padding: 14px 18px; background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 8px; font-size: 0.82rem; color: #94a3b8; display: flex; align-items: center; gap: 12px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);">
        <span style="color: #f59e0b; font-weight: 700; font-size: 0.85rem; letter-spacing: 0.04em;">ADVISORY:</span>
        <span><b>Engineering Notice:</b> {DISCLAIMER_TEXT}</span>
    </div>
    """)
    st.markdown(html, unsafe_allow_html=True)


def render_executive_kpi_card_row(cards: list[dict]) -> None:
    """Render modern executive KPI cards in a responsive auto-fitting grid that eliminates truncation."""
    from app.components.theme import render_kpi_grid
    render_kpi_grid(cards)


def metric_row(items: list[tuple[str, str, str | None]]) -> None:
    cols = st.columns(len(items))
    for col, (label, value, help_text) in zip(cols, items):
        col.metric(label, value, help=help_text)


def dataframe_csv_download(
    df: pd.DataFrame,
    csv_text: str,
    label: str,
    filename: str,
    key: str,
) -> None:
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button(
        label,
        data=csv_text.encode("utf-8"),
        file_name=filename,
        mime="text/csv",
        key=key,
    )


def render_signal_light_widget(plan, intersection) -> None:
    """Render an authentic, high-fidelity physical traffic signal fixture with MUTCD colors."""
    st.markdown("### Signal Timing Allocation")
    phases = list(plan.green.items())
    if not phases:
        return

    cols = st.columns(len(phases))

    for idx, (phase_id, green_s) in enumerate(phases):
        phase_obj = next((p for p in intersection.phases if p.id == phase_id), None)
        phase_name = getattr(phase_obj, "name", None) or f"Phase {phase_id}"
        app_val = getattr(phase_obj, "approach", None) or getattr(phase_obj, "approaches", phase_id)
        approaches = ", ".join(app_val) if isinstance(app_val, (list, tuple)) else str(app_val)
        share_pct = (green_s / plan.cycle * 100) if plan.cycle > 0 else 0.0

        is_active = (idx == 0)
        red_color = "#ef4444" if not is_active else "#221316"
        yellow_color = "#241f14"
        green_color = "#10b981" if is_active else "#0e1f18"
        border_highlight = "1px solid #10b981" if is_active else "1px solid rgba(255, 255, 255, 0.08)"

        html_code = sanitize_html(f"""
        <div style="background-color: #111625; border-radius: 8px; padding: 16px 12px; border: {border_highlight}; text-align: center; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-weight: 700; color: #f8fafc; font-size: 0.92rem;">{phase_name}</span>
                <span style="font-size: 0.72rem; padding: 2px 6px; border-radius: 4px; background: rgba(255, 255, 255, 0.06); color: #cbd5e1; font-family: monospace;">{share_pct:.1f}%</span>
            </div>
            <div style="font-size: 0.78rem; color: #94a3b8; margin-bottom: 12px; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                Approach: <span style="color: #e2e8f0; font-weight: 500;">{approaches}</span>
            </div>
            
            <!-- Signal Housing (Matte Industrial Cast Aluminum) -->
            <div style="background: #090d16; width: 52px; margin: 0 auto 12px auto; padding: 8px 6px; border-radius: 26px; border: 1px solid rgba(255, 255, 255, 0.1);">
                <div style="width: 32px; height: 32px; border-radius: 50%; margin: 4px auto; background-color: {red_color}; border: 1px solid rgba(0, 0, 0, 0.5);"></div>
                <div style="width: 32px; height: 32px; border-radius: 50%; margin: 4px auto; background-color: {yellow_color}; border: 1px solid rgba(0, 0, 0, 0.5);"></div>
                <div style="width: 32px; height: 32px; border-radius: 50%; margin: 4px auto; background-color: {green_color}; border: 1px solid rgba(0, 0, 0, 0.5);"></div>
            </div>
            
            <div style="font-family: 'JetBrains Mono', Consolas, monospace; font-size: 1.45rem; font-weight: 700; color: {'#10b981' if is_active else '#f1f5f9'};">
                {green_s:.1f} <span style="font-size: 0.8rem; font-weight: 400; color: #94a3b8;">s</span>
            </div>
            <div style="font-size: 0.72rem; color: #64748b; margin-top: 2px;">
                {'Active Green Phase' if is_active else 'Resting Red Phase'}
            </div>
        </div>
        """)
        with cols[idx]:
            st.markdown(html_code, unsafe_allow_html=True)
