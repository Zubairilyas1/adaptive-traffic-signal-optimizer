"""Apple-Sleek Fluid Liquid-Glass Design System & Theme Engine.

Key Features:
- Deep oceanic ambient canvas (#070b14)
- Liquid glassmorphism (rgba(18, 25, 42, 0.72) with 28px backdrop blur)
- Soft inner specular highlights (inset 0 1px 1px rgba(255, 255, 255, 0.18))
- Apple Electric Azure (#0071e3 / #3b82f6), Mint Emerald (#10b981), and Solar Amber (#f59e0b)
- ZERO NEON PURPLE of any shade
- Tactile squircle cards and responsive auto-fit grids that eliminate truncation (...)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import streamlit as st


def apply_theme() -> None:
    """Inject global CSS rules to create an iconic, fluid, liquid-glass Apple-sleek experience."""
    css = """
    <style>
    /* Global Canvas */
    .stApp {
        background-color: #070b14;
        color: #f1f5f9;
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", Roboto, "Inter", "Helvetica Neue", Arial, sans-serif;
    }

    /* Ambient Subtle Glow Orbs */
    .stApp::before {
        content: "";
        position: fixed;
        top: -120px;
        left: 20%;
        width: 650px;
        height: 650px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(37, 99, 235, 0.12) 0%, rgba(37, 99, 235, 0) 70%);
        pointer-events: none;
        z-index: 0;
    }

    .stApp::after {
        content: "";
        position: fixed;
        top: 35%;
        right: 10%;
        width: 550px;
        height: 550px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(16, 185, 129, 0.08) 0%, rgba(16, 185, 129, 0) 70%);
        pointer-events: none;
        z-index: 0;
    }

    /* Top Streamlit Header */
    header[data-testid="stHeader"] {
        background-color: rgba(7, 11, 20, 0.85);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
    }

    /* Main Container Padding & Max Width */
    .block-container {
        max-width: 1440px !important;
        padding-top: 1.8rem !important;
        padding-bottom: 3.5rem !important;
        padding-left: 2.2rem !important;
        padding-right: 2.2rem !important;
        position: relative;
        z-index: 1;
    }

    /* Headings */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
        font-weight: 700 !important;
        letter-spacing: -0.025em;
    }

    /* Streamlit Default Metrics Styling (Apple Squircle Glass) */
    div[data-testid="stMetric"] {
        background: rgba(18, 25, 42, 0.72);
        backdrop-filter: blur(24px);
        -webkit-backdrop-filter: blur(24px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 16px;
        padding: 16px 20px;
        box-shadow: 0 14px 34px -10px rgba(0, 0, 0, 0.5), inset 0 1px 1px rgba(255, 255, 255, 0.16);
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        background: rgba(24, 34, 56, 0.85);
        border-color: rgba(59, 130, 246, 0.35);
        box-shadow: 0 18px 40px -10px rgba(37, 99, 235, 0.2), inset 0 1px 2px rgba(255, 255, 255, 0.25);
    }
    div[data-testid="stMetricLabel"] {
        color: #94a3b8 !important;
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    div[data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-family: "JetBrains Mono", Consolas, monospace !important;
        font-size: 1.7rem !important;
        font-weight: 800 !important;
        letter-spacing: -0.02em;
    }
    div[data-testid="stMetricDelta"] {
        font-size: 0.78rem !important;
        font-weight: 600 !important;
    }

    /* Section Dividers */
    hr {
        border-color: rgba(255, 255, 255, 0.1) !important;
        margin: 1.75rem 0 !important;
    }

    /* Tabs (Apple Segmented Glass Style) */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        padding-bottom: 6px;
        background: transparent;
    }
    .stTabs [data-baseweb="tab"] {
        background: rgba(255, 255, 255, 0.04);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 10px 22px;
        color: #94a3b8;
        font-size: 0.9rem;
        font-weight: 600;
        transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #ffffff;
        background: rgba(255, 255, 255, 0.08);
        border-color: rgba(255, 255, 255, 0.18);
    }
    .stTabs [aria-selected="true"] {
        background: rgba(0, 113, 227, 0.2) !important;
        color: #60a5fa !important;
        border: 1px solid rgba(0, 113, 227, 0.45) !important;
        box-shadow: 0 4px 16px rgba(0, 113, 227, 0.25), inset 0 1px 1px rgba(255, 255, 255, 0.2) !important;
    }

    /* Dataframe Tables */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 14px;
        background-color: rgba(15, 23, 42, 0.85);
        backdrop-filter: blur(20px);
        overflow: hidden;
    }

    /* Primary Action Buttons (Apple Azure Glow) */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0071e3 0%, #005bb5 100%);
        color: #ffffff;
        font-weight: 700;
        letter-spacing: 0.02em;
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 12px;
        padding: 0.65rem 1.6rem;
        box-shadow: 0 8px 24px -4px rgba(0, 113, 227, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.3);
        transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1);
        min-width: 140px;
    }
    div.stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #0077ed 0%, #0066cc 100%);
        box-shadow: 0 12px 28px -4px rgba(0, 113, 227, 0.55), inset 0 1px 2px rgba(255, 255, 255, 0.4);
        transform: translateY(-2px);
    }
    div.stButton > button[kind="primary"]:active {
        transform: translateY(0);
        box-shadow: 0 4px 12px rgba(0, 113, 227, 0.4);
    }

    /* Secondary Action Buttons (Frosted Acrylic) */
    div.stButton > button[kind="secondary"] {
        background: rgba(255, 255, 255, 0.06);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        color: #f1f5f9;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 12px;
        padding: 0.65rem 1.4rem;
        font-weight: 600;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.1);
        transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    div.stButton > button[kind="secondary"]:hover {
        background: rgba(255, 255, 255, 0.12);
        border-color: rgba(255, 255, 255, 0.25);
        transform: translateY(-1px);
    }

    /* Alerts and Callouts */
    div[data-testid="stAlert"] {
        background: rgba(18, 25, 42, 0.75);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 14px;
        box-shadow: 0 8px 24px -6px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    }

    /* Breadcrumbs Bar (Floating Island) */
    .tmc-breadcrumbs {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 9999px;
        padding: 4px 14px;
        font-size: 0.76rem;
        color: #94a3b8;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 12px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.15);
    }
    .tmc-breadcrumbs span.active {
        color: #60a5fa;
        font-weight: 700;
    }

    /* Executive Command Header (Apple Frosted Squircle) */
    .command-header-box {
        background: rgba(18, 25, 42, 0.72);
        backdrop-filter: blur(28px);
        -webkit-backdrop-filter: blur(28px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 22px;
        padding: 26px 30px;
        margin-bottom: 24px;
        box-shadow: 0 18px 48px -12px rgba(0, 0, 0, 0.6), inset 0 1px 1px rgba(255, 255, 255, 0.18);
    }
    .command-header-title {
        font-size: 1.75rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0 0 6px 0;
        letter-spacing: -0.03em;
    }
    .command-header-sub {
        font-size: 0.95rem;
        color: #94a3b8;
        margin: 0;
        line-height: 1.55;
    }

    /* Telemetry Pill Chips (Rounded-Full Liquid Badges) */
    .tmc-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(255, 255, 255, 0.06);
        backdrop-filter: blur(14px);
        color: #cbd5e1;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 9999px;
        padding: 4px 12px;
        font-size: 0.75rem;
        font-family: "JetBrains Mono", Consolas, monospace;
        font-weight: 600;
        letter-spacing: 0.02em;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2);
    }
    .chip-green {
        color: #34d399;
        border-color: rgba(52, 211, 153, 0.35);
        background: rgba(16, 185, 129, 0.12);
    }
    .chip-cyan, .chip-blue, .chip-teal {
        color: #60a5fa;
        border-color: rgba(96, 165, 250, 0.35);
        background: rgba(37, 99, 235, 0.12);
    }
    .chip-amber {
        color: #fbbf24;
        border-color: rgba(251, 191, 36, 0.35);
        background: rgba(245, 158, 11, 0.12);
    }
    .chip-pink, .chip-red {
        color: #f87171;
        border-color: rgba(248, 113, 113, 0.35);
        background: rgba(239, 68, 68, 0.12);
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def render_breadcrumb(path: str = "HOME > TRAFFIC OPERATIONS CENTER") -> None:
    """Render an Apple-style floating breadcrumb island."""
    parts = [p.strip() for p in path.split(">")]
    spans = []
    for idx, part in enumerate(parts):
        is_last = idx == len(parts) - 1
        cls = 'class="active"' if is_last else ""
        spans.append(f"<span {cls}>{part}</span>")

    html = f"""
    <div class="tmc-breadcrumbs">
        <span>📍</span>
        {" &gt; ".join(spans)}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_header(
    title: str,
    subtitle: str,
    chips: Optional[List[Tuple[str, str]]] = None,
    badge_label: Optional[str] = None,
    badge_color: str = "blue",
    **kwargs: Any,
) -> None:
    """Render an authoritative, clean command-center header banner with Apple-style glass."""
    resolved_chips: List[Tuple[str, str]] = list(chips) if chips else []
    if badge_label:
        resolved_chips.append((badge_label, f"chip-{badge_color}"))

    chips_html = ""
    if resolved_chips:
        chips_spans = [f'<span class="tmc-chip {style_class}">{text}</span>' for text, style_class in resolved_chips]
        chips_html = f'<div style="margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px;">{" ".join(chips_spans)}</div>'

    html = f"""
    <div class="command-header-box">
        <div class="command-header-title">{title}</div>
        <div class="command-header-sub">{subtitle}</div>
        {chips_html}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_metric_card(
    label: str,
    value: str,
    delta: Optional[str] = None,
    delta_positive: bool = True,
    icon: str = "📊",
    help_text: Optional[str] = None,
) -> str:
    """Return HTML string for an Apple frosted squircle metric card that never truncates."""
    delta_color = "#34d399" if delta_positive else "#f87171"
    delta_html = f'<div style="font-size: 0.72rem; font-weight: 600; color: {delta_color}; margin-top: 4px;">{delta}</div>' if delta else ""
    title_attr = f'title="{help_text}"' if help_text else ""

    return f"""
    <div style="background: rgba(18, 25, 42, 0.72); backdrop-filter: blur(24px); -webkit-backdrop-filter: blur(24px); border: 1px solid rgba(255, 255, 255, 0.12); border-radius: 16px; padding: 16px 20px; box-shadow: 0 14px 34px -10px rgba(0, 0, 0, 0.5), inset 0 1px 1px rgba(255, 255, 255, 0.16); min-width: 140px; display: flex; justify-content: space-between; align-items: center;" {title_attr}>
        <div style="min-width: 0; flex: 1;">
            <div style="font-size: 0.75rem; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                {label}
            </div>
            <div style="font-family: 'JetBrains Mono', Consolas, monospace; font-size: 1.6rem; font-weight: 800; color: #ffffff; letter-spacing: -0.02em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                {value}
            </div>
            {delta_html}
        </div>
        <div style="flex-shrink: 0; margin-left: 12px; font-size: 1.45rem; opacity: 0.9;">
            {icon}
        </div>
    </div>
    """


def render_kpi_grid(cards: List[Dict[str, Any]]) -> None:
    """Render a responsive auto-fitting grid of KPI cards that never truncates or overlaps."""
    cards_html = [
        render_metric_card(
            label=c.get("label", c.get("header", "METRIC")),
            value=str(c.get("value", "0")),
            delta=c.get("delta"),
            delta_positive=c.get("delta_positive", True),
            icon=c.get("icon", "📊"),
            help_text=c.get("help"),
        )
        for c in cards
    ]
    grid_html = f"""
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 20px;">
        {"".join(cards_html)}
    </div>
    """
    st.markdown(grid_html, unsafe_allow_html=True)
