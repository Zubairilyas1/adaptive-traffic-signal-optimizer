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

from app.components.theme import get_theme_tokens, is_dark_mode, sanitize_html


DISCLAIMER_TEXT = (
    "Research prototype for autonomous signal timing estimation. "
    "All real-world deployments require validation and review by a licensed municipal traffic engineer."
)


def show_disclaimer() -> None:
    """Render a clean, professional engineering advisory notice in the footer."""
    t = get_theme_tokens()
    html = sanitize_html(f"""
    <div style="margin-top: 2rem; padding: 14px 18px; background: {t['card_bg']}; border: {t['card_border']}; border-radius: 10px; font-size: 0.82rem; color: {t['text_muted']}; display: flex; align-items: center; gap: 12px; box-shadow: {t['card_shadow']};">
        <span style="color: #d97706; font-weight: 700; font-size: 0.85rem; letter-spacing: 0.04em;">ADVISORY:</span>
        <span><b>Engineering Notice:</b> {DISCLAIMER_TEXT}</span>
    </div>
    """)
    st.markdown(html, unsafe_allow_html=True)


def render_studio_card(
    number: str,
    title: str,
    category_badge: str,
    description: str,
    telemetry_tags: list[str],
) -> str:
    """Render a premium minimal, engineering-grade studio card with 24px padding and monochromatic accents."""
    t = get_theme_tokens()
    pill_bg = t.get("pill_bg", "#1E293B")
    pill_text = t.get("pill_text", "#94A3B8")
    tags_html = " ".join([
        f'<span style="font-family: \'JetBrains Mono\', Consolas, monospace; background: {pill_bg}; color: {pill_text}; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 500; letter-spacing: -0.01em;">{tag}</span>'
        for tag in telemetry_tags
    ])

    html = f"""
    <div class="studio-card-container">
        <div>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-size: 0.95rem; font-weight: 700; color: {t['title_color']}; letter-spacing: -0.02em;">
                    {number} · {title}
                </span>
                <span style="font-size: 10px; font-weight: 600; padding: 2.5px 8px; border-radius: 6px; background: {t['pill_bg']}; color: {t['pill_text']}; letter-spacing: 0.04em;">
                    {category_badge}
                </span>
            </div>
            <div style="font-size: 0.84rem; color: {t['text_muted']}; line-height: 1.5; margin-bottom: 12px;">
                {description}
            </div>
        </div>
        <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center;">
            {tags_html}
        </div>
    </div>
    """
    return sanitize_html(html)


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

    t = get_theme_tokens()
    dark = is_dark_mode()

    for idx, (phase_id, green_s) in enumerate(phases):
        phase_obj = next((p for p in intersection.phases if p.id == phase_id), None)
        phase_name = getattr(phase_obj, "name", None) or f"Phase {phase_id}"
        app_val = getattr(phase_obj, "approach", None) or getattr(phase_obj, "approaches", phase_id)
        approaches = ", ".join(app_val) if isinstance(app_val, (list, tuple)) else str(app_val)
        share_pct = (green_s / plan.cycle * 100) if plan.cycle > 0 else 0.0

        # This is the PLAN, not a live signal: no phase is shown as "active" (phase 1 used
        # to be drawn green and every other phase red, as if it were the live state).
        is_active = False
        red_color = "#221316" if dark else "#331215"
        yellow_color = "#241f14" if dark else "#352a12"
        green_color = "#0e1f18" if dark else "#0f2e22"
        border_highlight = t["card_border"]

        html_code = sanitize_html(f"""
        <div style="background-color: {t['card_bg']}; border-radius: 10px; padding: 16px 12px; border: {border_highlight}; text-align: center; box-shadow: {t['card_shadow']};">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-weight: 700; color: {t['title_color']}; font-size: 0.92rem;">{phase_name}</span>
                <span style="font-size: 0.72rem; padding: 2px 6px; border-radius: 4px; background: {t['badge_bg']}; color: {t['badge_text']}; border: {t['badge_border']}; font-family: monospace;">{share_pct:.1f}%</span>
            </div>
            <div style="font-size: 0.78rem; color: {t['text_muted']}; margin-bottom: 12px; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                Approach: <span style="color: {t['title_color']}; font-weight: 600;">{approaches}</span>
            </div>
            
            <!-- Signal Housing (Matte Industrial Cast Aluminum) -->
            <div style="background: {'#090d16' if dark else '#1e293b'}; width: 52px; margin: 0 auto 12px auto; padding: 8px 6px; border-radius: 26px; border: 1px solid {'rgba(255,255,255,0.1)' if dark else '#334155'}; box-shadow: 0 2px 6px rgba(0,0,0,0.15);">
                <div style="width: 32px; height: 32px; border-radius: 50%; margin: 4px auto; background-color: {red_color}; border: 1px solid rgba(0, 0, 0, 0.4);"></div>
                <div style="width: 32px; height: 32px; border-radius: 50%; margin: 4px auto; background-color: {yellow_color}; border: 1px solid rgba(0, 0, 0, 0.4);"></div>
                <div style="width: 32px; height: 32px; border-radius: 50%; margin: 4px auto; background-color: {green_color}; border: 1px solid rgba(0, 0, 0, 0.4);"></div>
            </div>
            
            <div style="font-family: 'JetBrains Mono', Consolas, monospace; font-size: 1.45rem; font-weight: 700; color: {'#10b981' if (is_active and dark) else ('#047857' if is_active else t['title_color'])};">
                {green_s:.1f} <span style="font-size: 0.8rem; font-weight: 400; color: {t['text_muted']};">s</span>
            </div>
            <div style="font-size: 0.72rem; color: {t['text_muted']}; margin-top: 2px;">
                green per cycle
            </div>
        </div>
        """)
        with cols[idx]:
            st.markdown(html_code, unsafe_allow_html=True)

    # One cycle drawn to scale: each phase's green, then the lost time (clearance)
    palette = ["#10b981", "#3b82f6", "#a855f7", "#f59e0b", "#ec4899", "#14b8a6", "#6366f1", "#84cc16"]
    segs, lost_each = [], (plan.cycle - sum(plan.green.values())) / max(1, len(phases))
    for k, (phase_id, green_s) in enumerate(phases):
        segs.append((f"{phase_id} green {green_s:.0f}s", green_s, palette[k % len(palette)]))
        segs.append(("clearance", lost_each, "#94a3b8"))
    bar = "".join(
        f'<div title="{label}" style="flex: {max(w, 0.01):.3f}; background: {c}; height: 14px;"></div>' for label, w, c in segs
    )
    st.markdown(sanitize_html(f"""
    <div style="margin-top: 10px; font-size: 0.75rem; color: {t['text_muted']};">One {plan.cycle:.0f} s cycle (hover for details):</div>
    <div style="display: flex; border-radius: 6px; overflow: hidden; margin-top: 4px;">{bar}</div>
    """), unsafe_allow_html=True)
