"""Swiss-Precision Industrial Design System & Theme Engine.

Key Architectural Standards:
- Matte Obsidian Canvas (#090d16) with zero glowing orbs
- Flat matte slate cards (#111625) with hairline 1px borders (rgba(255, 255, 255, 0.08))
- Solid Municipal Cobalt (#2563eb) primary actions (no rainbow gradients)
- MUTCD Standard Signal Palette: Emerald (#10b981), Amber (#f59e0b), Crimson (#ef4444)
- ZERO NEON PURPLE of any shade
- Disciplined Swiss typography with clean system sans-serif and tabular monospace numerals
- Responsive auto-fit grids that prevent text truncation and element clipping
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import streamlit as st


def apply_theme() -> None:
    """Inject global CSS rules to create an authentic Swiss-precision engineering interface."""
    css = """
    <style>
    /* Global Matte Obsidian Canvas */
    .stApp {
        background-color: #090d16;
        color: #f1f5f9;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Inter", "Helvetica Neue", Arial, sans-serif;
    }

    /* Top Streamlit Header */
    header[data-testid="stHeader"] {
        background-color: #090d16;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }

    /* Main Container Padding & Max Width */
    .block-container {
        max-width: 1440px !important;
        padding-top: 1.5rem !important;
        padding-bottom: 3.5rem !important;
        padding-left: 2.2rem !important;
        padding-right: 2.2rem !important;
        position: relative;
        z-index: 1;
    }

    /* Headings */
    h1, h2, h3, h4, h5, h6 {
        color: #f8fafc !important;
        font-weight: 700 !important;
        letter-spacing: -0.025em;
    }

    /* Streamlit Default Metrics Styling (Matte Precision Card) */
    div[data-testid="stMetric"] {
        background: #111625;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
        transition: border-color 0.18s ease, transform 0.18s ease;
    }
    div[data-testid="stMetric"]:hover {
        border-color: rgba(37, 99, 235, 0.4);
        transform: translateY(-1px);
    }
    div[data-testid="stMetricLabel"] {
        color: #94a3b8 !important;
        font-size: 0.72rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    div[data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-family: "JetBrains Mono", Consolas, monospace !important;
        font-size: 1.65rem !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em;
    }
    div[data-testid="stMetricDelta"] {
        font-size: 0.75rem !important;
        font-weight: 600 !important;
    }

    /* Section Dividers */
    hr {
        border-color: rgba(255, 255, 255, 0.08) !important;
        margin: 1.5rem 0 !important;
    }

    /* Tabs (Matte Precision Segmented Bar) */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        padding-bottom: 6px;
        background: transparent;
    }
    .stTabs [data-baseweb="tab"] {
        background: #111625;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 8px;
        padding: 8px 18px;
        color: #94a3b8;
        font-size: 0.88rem;
        font-weight: 600;
        transition: all 0.16s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #f8fafc;
        background: #161e32;
        border-color: rgba(255, 255, 255, 0.16);
    }
    .stTabs [aria-selected="true"] {
        background: #182238 !important;
        color: #f8fafc !important;
        border: 1px solid #2563eb !important;
        box-shadow: none !important;
    }

    /* Dataframe Tables */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        background-color: #111625;
        overflow: hidden;
    }

    /* Primary Action Buttons (Solid Municipal Cobalt) */
    div.stButton > button[kind="primary"] {
        background: #2563eb;
        color: #ffffff;
        font-weight: 600;
        font-size: 0.9rem;
        letter-spacing: 0.01em;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 8px;
        padding: 0.6rem 1.4rem;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
        transition: background-color 0.16s ease, transform 0.16s ease;
        min-width: 130px;
    }
    div.stButton > button[kind="primary"]:hover {
        background: #1d4ed8;
        border-color: rgba(255, 255, 255, 0.25);
        transform: translateY(-1px);
    }
    div.stButton > button[kind="primary"]:active {
        background: #1e40af;
        transform: translateY(0);
    }

    /* Secondary Action Buttons (Matte Slate) */
    div.stButton > button[kind="secondary"] {
        background: #182032;
        color: #f1f5f9;
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 8px;
        padding: 0.6rem 1.3rem;
        font-weight: 600;
        font-size: 0.88rem;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
        transition: background-color 0.16s ease, border-color 0.16s ease;
    }
    div.stButton > button[kind="secondary"]:hover {
        background: #202b42;
        border-color: rgba(255, 255, 255, 0.2);
    }

    /* Alerts and Callouts */
    div[data-testid="stAlert"] {
        background: #111625;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.3);
    }

    /* Breadcrumbs Bar (Clean Geometric Pill) */
    .tmc-breadcrumbs {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: #111625;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 6px;
        padding: 4px 12px;
        font-size: 0.72rem;
        color: #94a3b8;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 12px;
    }
    .tmc-breadcrumbs span.active {
        color: #60a5fa;
        font-weight: 700;
    }

    /* Executive Command Header (Matte Slate Surface) */
    .command-header-box {
        background: #111625;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 22px 26px;
        margin-bottom: 22px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
    }
    .command-header-title {
        font-size: 1.65rem;
        font-weight: 700;
        color: #ffffff;
        margin: 0 0 6px 0;
        letter-spacing: -0.025em;
    }
    .command-header-sub {
        font-size: 0.92rem;
        color: #94a3b8;
        margin: 0;
        line-height: 1.5;
    }

    /* Telemetry Pill Chips (Clean Micro Badges) */
    .tmc-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #182032;
        color: #cbd5e1;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 6px;
        padding: 3px 10px;
        font-size: 0.74rem;
        font-family: "JetBrains Mono", Consolas, monospace;
        font-weight: 600;
        letter-spacing: 0.02em;
    }
    .chip-green {
        color: #10b981;
        border-color: rgba(16, 185, 129, 0.3);
        background: rgba(16, 185, 129, 0.08);
    }
    .chip-cyan, .chip-blue, .chip-teal {
        color: #60a5fa;
        border-color: rgba(96, 165, 250, 0.3);
        background: rgba(37, 99, 235, 0.08);
    }
    .chip-amber {
        color: #f59e0b;
        border-color: rgba(245, 158, 11, 0.3);
        background: rgba(245, 158, 11, 0.08);
    }
    .chip-pink, .chip-red {
        color: #ef4444;
        border-color: rgba(239, 68, 68, 0.3);
        background: rgba(239, 68, 68, 0.08);
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def sanitize_html(html_str: str) -> str:
    """Strip all leading and trailing indentation from each line of HTML.

    Prevents Markdown parsers from interpreting indented HTML lines (4+ spaces)
    as indented code blocks (<pre><code>).
    """
    return "\n".join(line.strip() for line in html_str.splitlines() if line.strip())


def render_breadcrumb(path: str = "HOME > TRAFFIC OPERATIONS CENTER") -> None:
    """Render a clean, minimal breadcrumb bar without emoji clutter."""
    parts = [p.strip() for p in path.split(">")]
    spans = []
    for idx, part in enumerate(parts):
        is_last = idx == len(parts) - 1
        cls = 'class="active"' if is_last else ""
        spans.append(f"<span {cls}>{part}</span>")

    html = sanitize_html(f"""
    <div class="tmc-breadcrumbs">
        {" / ".join(spans)}
    </div>
    """)
    st.markdown(html, unsafe_allow_html=True)


def render_header(
    title: str,
    subtitle: str,
    chips: Optional[List[Tuple[str, str]]] = None,
    badge_label: Optional[str] = None,
    badge_color: str = "blue",
    **kwargs: Any,
) -> None:
    """Render an authoritative, clean command-center header banner with matte slate finish."""
    resolved_chips: List[Tuple[str, str]] = list(chips) if chips else []
    if badge_label:
        resolved_chips.append((badge_label, f"chip-{badge_color}"))

    chips_html = ""
    if resolved_chips:
        chips_spans = [f'<span class="tmc-chip {style_class}">{text}</span>' for text, style_class in resolved_chips]
        chips_html = f'<div style="margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px;">{" ".join(chips_spans)}</div>'

    html = sanitize_html(f"""
    <div class="command-header-box">
        <div class="command-header-title">{title}</div>
        <div class="command-header-sub">{subtitle}</div>
        {chips_html}
    </div>
    """)
    st.markdown(html, unsafe_allow_html=True)


def render_metric_card(
    label: str,
    value: str,
    delta: Optional[str] = None,
    delta_positive: bool = True,
    icon: Optional[str] = None,
    help_text: Optional[str] = None,
    domain: Optional[str] = None,
) -> str:
    """Return HTML string for a Swiss-precision matte metric card with domain grouping."""
    delta_color = "#10b981" if delta_positive else "#ef4444"
    delta_html = f'<div style="font-size: 0.72rem; font-weight: 600; color: {delta_color}; margin-top: 4px;">{delta}</div>' if delta else ""
    title_attr = f'title="{help_text}"' if help_text else ""
    has_icon = icon is not None and str(icon).strip() not in ("", "None")
    icon_html = f'<div style="flex-shrink: 0; margin-left: 12px; font-size: 1.25rem; opacity: 0.75;">{icon}</div>' if has_icon else ""
    domain_html = f'<div style="font-size: 0.65rem; font-weight: 700; color: #60a5fa; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 3px;">{domain}</div>' if domain else ""

    raw_html = f"""
    <div style="background: #111625; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 18px; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35); min-width: 140px; display: flex; justify-content: space-between; align-items: center;" {title_attr}>
        <div style="min-width: 0; flex: 1;">
            {domain_html}
            <div style="font-size: 0.72rem; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                {label}
            </div>
            <div style="font-family: 'JetBrains Mono', Consolas, monospace; font-size: 1.55rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                {value}
            </div>
            {delta_html}
        </div>
        {icon_html}
    </div>
    """
    return sanitize_html(raw_html)


def render_kpi_grid(cards: List[Dict[str, Any]]) -> None:
    """Render a responsive auto-fitting grid of KPI cards that never truncates or overlaps."""
    cards_html = [
        render_metric_card(
            label=c.get("label", c.get("header", "METRIC")),
            value=str(c.get("value", "0")),
            delta=c.get("delta"),
            delta_positive=c.get("delta_positive", True),
            icon=c.get("icon"),
            help_text=c.get("help"),
            domain=c.get("domain"),
        )
        for c in cards
    ]
    grid_html = sanitize_html(f"""
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 20px;">
        {"\n".join(cards_html)}
    </div>
    """)
    st.markdown(grid_html, unsafe_allow_html=True)
