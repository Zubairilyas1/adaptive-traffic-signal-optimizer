"""Cupertino Clean / Scandinavian Minimalist Design System & Theme Engine.

Key Architectural Standards:
- Crisp Porcelain Canvas (#F8FAFC) with refined light depth
- Pure White Surfaces (#FFFFFF) with hairline 1px borders (#E2E8F0) and subtle ambient elevation
- Solid Municipal Cobalt (#2563EB) primary actions
- MUTCD Standard Jewel-Tone Signal Palette: Emerald (#059669), Amber (#D97706), Crimson (#DC2626)
- ZERO NEON PURPLE of any shade
- Apple-grade typography (SF Pro / System Sans-Serif) with crisp tabular numerals
- Responsive auto-fit grids that eliminate text truncation and element clipping
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import streamlit as st


def apply_theme() -> None:
    """Inject global CSS rules to create an authentic Cupertino Clean engineering interface."""
    css = """
    <style>
    /* Global Cupertino Clean Porcelain Canvas */
    .stApp {
        background-color: #f8fafc;
        color: #0f172a;
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", Roboto, "Inter", "Helvetica Neue", Arial, sans-serif;
    }

    /* Top Streamlit Header */
    header[data-testid="stHeader"] {
        background-color: #f8fafc;
        border-bottom: 1px solid #e2e8f0;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #f1f5f9;
        border-right: 1px solid #e2e8f0;
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #0f172a !important;
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span {
        color: #475569;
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
        color: #0f172a !important;
        font-weight: 700 !important;
        letter-spacing: -0.025em;
    }
    p, span, label {
        color: #334155;
    }

    /* Streamlit Default Metrics Styling (Pure White Card) */
    div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05), 0 6px 16px -2px rgba(0, 0, 0, 0.02);
        transition: border-color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
    }
    div[data-testid="stMetric"]:hover {
        border-color: #93c5fd;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.08);
        transform: translateY(-1px);
    }
    div[data-testid="stMetricLabel"] {
        color: #64748b !important;
        font-size: 0.72rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    div[data-testid="stMetricValue"] {
        color: #0f172a !important;
        font-family: "JetBrains Mono", "SF Mono", Consolas, monospace !important;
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
        border-color: #e2e8f0 !important;
        margin: 1.5rem 0 !important;
    }

    /* Tabs (Cupertino Segmented Navigation) */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 6px;
        background: transparent;
    }
    .stTabs [data-baseweb="tab"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 8px 18px;
        color: #64748b;
        font-size: 0.88rem;
        font-weight: 600;
        transition: all 0.16s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #0f172a;
        background: #f8fafc;
        border-color: #cbd5e1;
    }
    .stTabs [aria-selected="true"] {
        background: #eff6ff !important;
        color: #1d4ed8 !important;
        border: 1px solid #bfdbfe !important;
        font-weight: 700 !important;
        box-shadow: 0 1px 2px rgba(37, 99, 235, 0.08) !important;
    }

    /* Dataframe Tables */
    div[data-testid="stDataFrame"] {
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        background-color: #ffffff;
        overflow: hidden;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
    }

    /* Primary Action Buttons (Solid Municipal Cobalt) */
    div.stButton > button[kind="primary"] {
        background: #2563eb;
        color: #ffffff;
        font-weight: 600;
        font-size: 0.9rem;
        letter-spacing: 0.01em;
        border: 1px solid #1d4ed8;
        border-radius: 8px;
        padding: 0.6rem 1.4rem;
        box-shadow: 0 1px 3px rgba(37, 99, 235, 0.25);
        transition: background-color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease;
        min-width: 130px;
    }
    div.stButton > button[kind="primary"]:hover {
        background: #1d4ed8;
        box-shadow: 0 4px 10px rgba(37, 99, 235, 0.35);
        transform: translateY(-1px);
    }
    div.stButton > button[kind="primary"]:active {
        background: #1e40af;
        transform: translateY(0);
    }

    /* Secondary Action Buttons (Cupertino Clean White) */
    div.stButton > button[kind="secondary"] {
        background: #ffffff;
        color: #1e293b;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 0.6rem 1.3rem;
        font-weight: 600;
        font-size: 0.88rem;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
        transition: background-color 0.16s ease, border-color 0.16s ease, transform 0.16s ease;
    }
    div.stButton > button[kind="secondary"]:hover {
        background: #f8fafc;
        border-color: #94a3b8;
        color: #0f172a;
        transform: translateY(-1px);
    }

    /* Alerts and Callouts */
    div[data-testid="stAlert"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
    }

    /* Expanders (Accordions) */
    div[data-testid="stExpander"] {
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03) !important;
        margin-bottom: 10px;
    }
    div[data-testid="stExpander"] summary {
        color: #0f172a !important;
        font-weight: 600 !important;
    }

    /* Breadcrumbs Bar */
    .tmc-breadcrumbs {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 5px 14px;
        font-size: 0.72rem;
        color: #64748b;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 12px;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
    }
    .tmc-breadcrumbs span.active {
        color: #2563eb;
        font-weight: 700;
    }

    /* Executive Command Header (Elevated Pure White Surface) */
    .command-header-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 22px 26px;
        margin-bottom: 22px;
        box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04), 0 8px 24px -4px rgba(0, 0, 0, 0.03);
    }
    .command-header-title {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0 0 6px 0;
        letter-spacing: -0.025em;
    }
    .command-header-sub {
        font-size: 0.92rem;
        color: #475569;
        margin: 0;
        line-height: 1.5;
    }

    /* Telemetry Pill Chips (Clean Micro Badges) */
    .tmc-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #f1f5f9;
        color: #334155;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 3px 10px;
        font-size: 0.74rem;
        font-family: "JetBrains Mono", Consolas, monospace;
        font-weight: 600;
        letter-spacing: 0.02em;
    }
    .chip-green {
        color: #047857;
        border-color: #a7f3d0;
        background: #ecfdf5;
    }
    .chip-cyan, .chip-blue, .chip-teal {
        color: #1d4ed8;
        border-color: #bfdbfe;
        background: #eff6ff;
    }
    .chip-amber {
        color: #b45309;
        border-color: #fde68a;
        background: #fffbeb;
    }
    .chip-pink, .chip-red {
        color: #b91c1c;
        border-color: #fecaca;
        background: #fef2f2;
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
    """Render an authoritative, clean command-center header banner with Cupertino Clean finish."""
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
    """Return HTML string for a Cupertino-clean pure white metric card with domain grouping."""
    delta_color = "#059669" if delta_positive else "#dc2626"
    delta_html = f'<div style="font-size: 0.72rem; font-weight: 600; color: {delta_color}; margin-top: 4px;">{delta}</div>' if delta else ""
    title_attr = f'title="{help_text}"' if help_text else ""
    has_icon = icon is not None and str(icon).strip() not in ("", "None")
    icon_html = f'<div style="flex-shrink: 0; margin-left: 12px; font-size: 1.25rem; opacity: 0.75;">{icon}</div>' if has_icon else ""
    domain_html = f'<div style="font-size: 0.65rem; font-weight: 700; color: #2563eb; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 3px;">{domain}</div>' if domain else ""

    raw_html = f"""
    <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px 18px; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04), 0 6px 16px -2px rgba(0, 0, 0, 0.02); min-width: 140px; display: flex; justify-content: space-between; align-items: center;" {title_attr}>
        <div style="min-width: 0; flex: 1;">
            {domain_html}
            <div style="font-size: 0.72rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                {label}
            </div>
            <div style="font-family: 'JetBrains Mono', 'SF Mono', Consolas, monospace; font-size: 1.55rem; font-weight: 700; color: #0f172a; letter-spacing: -0.02em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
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
