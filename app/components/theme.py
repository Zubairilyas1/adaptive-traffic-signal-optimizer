"""Dual-Regime Design System & Dynamic Theme Engine (Cupertino Light & Obsidian Dark).

Key Architectural Standards:
- Seamless 1-Click Runtime Theme Switcher:
  * ☀️ Cupertino Clean / Scandinavian Minimalist Light Mode (Porcelain #F8FAFC, Pure White #FFFFFF cards)
  * 🌙 Swiss-Precision Industrial Dark Mode (Matte Obsidian #090D16, Flat Slate #111625 cards)
- Solid Municipal Cobalt (#2563EB) primary actions
- MUTCD Standard Jewel-Tone Signal Palette: Emerald, Amber, Crimson
- ZERO NEON PURPLE of any shade
- Disciplined typography with clean system sans-serif and tabular monospace numerals
- Responsive auto-fit grids that eliminate text truncation and element clipping
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import streamlit as st


def get_theme_mode() -> str:
    """Return active theme mode: 'light' or 'dark'. Default is 'light'."""
    return st.session_state.get("theme_mode", "light")


def is_dark_mode() -> bool:
    """Return True if dark mode is active."""
    return get_theme_mode() == "dark"


def set_theme_mode(mode: str) -> None:
    """Set active theme mode: 'light' or 'dark'."""
    if mode in ("light", "dark"):
        st.session_state["theme_mode"] = mode


def render_theme_toggle(key: Optional[str] = None) -> str:
    """Render a clean, minimal Theme Mode toggle in the sidebar without emojis.

    Catches duplicate element keys gracefully when navigating between multi-page views.
    """
    current = get_theme_mode()
    toggle_key = key or "app_theme_mode_toggle_switch"

    try:
        is_dark = st.sidebar.toggle(
            "Dark Theme",
            value=(current == "dark"),
            key=toggle_key,
            help="Toggle between Premium Dark (#0B0F17) and Cupertino Light (#F8FAFC) appearances.",
        )
    except Exception:
        # If toggle with this key was already rendered in current execution, return current mode
        return current

    # Circular Reveal Transition / Theme Ripple Injector for st.toggle
    ripple_html = """
    <script>
    (function() {
      try {
        const pDoc = window.parent.document;
        if (!pDoc) return;

        // Always clean up any previous ripple elements
        pDoc.querySelectorAll('.optiflow-theme-ripple').forEach(el => el.remove());

        if (!pDoc.getElementById('optiflow-ripple-styles')) {
          const style = pDoc.createElement('style');
          style.id = 'optiflow-ripple-styles';
          style.textContent = `
            .optiflow-theme-ripple {
              position: fixed !important;
              inset: 0 !important;
              width: 100vw !important;
              height: 100vh !important;
              pointer-events: none !important;
              z-index: 99999999 !important;
              will-change: clip-path, opacity;
            }
          `;
          pDoc.head.appendChild(style);
        }

        // Always replace any existing click handler so new logic takes effect immediately
        if (pDoc._optiflowToggleHandler) {
          pDoc.removeEventListener('click', pDoc._optiflowToggleHandler, true);
        }

        const toggleHandler = function(e) {
          // only the theme switch itself (key contains "theme_mode_toggle"); matching every checkbox
          // flashed a full-screen colour wipe on unrelated controls
          const toggleWrapper = e.target.closest('[class*="st-key-"][class*="theme_mode_toggle"]');
          if (!toggleWrapper) return;

          const isCurrentlyChecked = toggleWrapper.querySelector('input') ? toggleWrapper.querySelector('input').checked : false;
          const willBeDark = !isCurrentlyChecked;
          const targetBg = willBeDark ? '#0B0F17' : '#F8FAFC';

          const x = e.clientX || (window.parent.innerWidth / 2);
          const y = e.clientY || 0;
          const maxRadius = Math.hypot(
            Math.max(x, window.parent.innerWidth - x),
            Math.max(y, window.parent.innerHeight - y)
          );

          // Clean up any existing ripple before starting a new one
          pDoc.querySelectorAll('.optiflow-theme-ripple').forEach(el => el.remove());

          const overlay = pDoc.createElement('div');
          overlay.className = 'optiflow-theme-ripple';
          overlay.style.backgroundColor = targetBg;
          overlay.style.clipPath = 'circle(0px at ' + x + 'px ' + y + 'px)';
          overlay.style.pointerEvents = 'none';
          overlay.style.opacity = '1';
          pDoc.body.appendChild(overlay);

          // Force reflow so transition is guaranteed to animate from 0px
          void overlay.offsetWidth;

          overlay.style.transition = 'clip-path 380ms cubic-bezier(0.22, 1, 0.36, 1)';
          overlay.style.clipPath = 'circle(' + maxRadius + 'px at ' + x + 'px ' + y + 'px)';

          // Fade out and remove cleanly from DOM
          setTimeout(() => {
            overlay.style.transition = 'opacity 140ms ease-out';
            overlay.style.opacity = '0';
            setTimeout(() => {
              if (overlay && overlay.parentNode) {
                overlay.parentNode.removeChild(overlay);
              }
            }, 150);
          }, 360);
        };

        pDoc._optiflowToggleHandler = toggleHandler;
        pDoc.addEventListener('click', toggleHandler, true);
      } catch (err) {}
    })();
    </script>
    """
    st.iframe(ripple_html, height=1, width=1)  # app-authored HTML (trusted)

    new_mode = "dark" if is_dark else "light"
    if new_mode != current:
        st.session_state["theme_mode"] = new_mode
        st.rerun()
    return new_mode


def get_theme_tokens() -> Dict[str, str]:
    """Return semantic design tokens based on the Premium Minimal palette."""
    if is_dark_mode():
        return {
            "mode": "dark",
            "canvas_bg": "#0B0F17",
            "card_bg": "#111827",
            "card_border": "1px solid #1F2937",
            "card_shadow": "0 1px 3px rgba(0, 0, 0, 0.25)",
            "subtle_bg": "#1E293B",
            "subtle_border": "1px solid #1F2937",
            "title_color": "#F8FAFC",
            "text_color": "#E2E8F0",
            "text_muted": "#94A3B8",
            "primary_accent": "#3B82F6",
            "badge_bg": "#1E293B",
            "badge_border": "1px solid #1F2937",
            "badge_text": "#94A3B8",
            "pill_bg": "#1E293B",
            "pill_text": "#94A3B8",
            "dot_p1": "#3B82F6",
            "dot_p2": "#10B981",
            "dot_p3": "#F59E0B",
            "dot_danger": "#EF4444",
            "phase1_banner_bg": "#111827",
            "phase1_banner_bar": "#3B82F6",
            "phase1_banner_text": "#94A3B8",
            "phase2_banner_bg": "#111827",
            "phase2_banner_bar": "#10B981",
            "phase2_banner_text": "#94A3B8",
            "phase3_banner_bg": "#111827",
            "phase3_banner_bar": "#F59E0B",
            "phase3_banner_text": "#94A3B8",
            "phase1_tag_bg": "#1E293B",
            "phase1_tag_text": "#94A3B8",
            "phase1_tag_border": "none",
            "phase2_tag_bg": "#1E293B",
            "phase2_tag_text": "#94A3B8",
            "phase2_tag_border": "none",
            "phase3_tag_bg": "#1E293B",
            "phase3_tag_text": "#94A3B8",
            "phase3_tag_border": "none",
        }
    else:
        return {
            "mode": "light",
            "canvas_bg": "#F8FAFC",
            "card_bg": "#FFFFFF",
            "card_border": "1px solid #E2E8F0",
            "card_shadow": "0 1px 3px rgba(0, 0, 0, 0.05), 0 6px 16px -2px rgba(0, 0, 0, 0.02)",
            "subtle_bg": "#F1F5F9",
            "subtle_border": "1px solid #E2E8F0",
            "title_color": "#0F172A",
            "text_color": "#334155",
            "text_muted": "#64748B",
            "primary_accent": "#2563EB",
            "badge_bg": "#F1F5F9",
            "badge_border": "1px solid #E2E8F0",
            "badge_text": "#475569",
            "pill_bg": "#F1F5F9",
            "pill_text": "#475569",
            "dot_p1": "#2563EB",
            "dot_p2": "#059669",
            "dot_p3": "#D97706",
            "dot_danger": "#DC2626",
            "phase1_banner_bg": "#F8FAFC",
            "phase1_banner_bar": "#2563EB",
            "phase1_banner_text": "#475569",
            "phase2_banner_bg": "#F8FAFC",
            "phase2_banner_bar": "#059669",
            "phase2_banner_text": "#475569",
            "phase3_banner_bg": "#F8FAFC",
            "phase3_banner_bar": "#D97706",
            "phase3_banner_text": "#475569",
            "phase1_tag_bg": "#F1F5F9",
            "phase1_tag_text": "#475569",
            "phase1_tag_border": "none",
            "phase2_tag_bg": "#F1F5F9",
            "phase2_tag_text": "#475569",
            "phase2_tag_border": "none",
            "phase3_tag_bg": "#F1F5F9",
            "phase3_tag_text": "#475569",
            "phase3_tag_border": "none",
        }


def render_phase_divider(phase_num: int, phase_title: str) -> None:
    """Render a decluttered micro-typography section header with a 6px semantic dot and hairline rule."""
    t = get_theme_tokens()
    dots = {1: t.get("dot_p1", "#3B82F6"), 2: t.get("dot_p2", "#10B981"), 3: t.get("dot_p3", "#F59E0B")}
    dot_color = dots.get(phase_num, "#3B82F6")
    rule_color = "#1F2937" if is_dark_mode() else "#E2E8F0"

    html = sanitize_html(f"""
    <div style="display: flex; align-items: center; gap: 8px; margin: 26px 0 14px 0;">
        <span style="width: 6px; height: 6px; border-radius: 50%; background-color: {dot_color}; display: inline-block; flex-shrink: 0;"></span>
        <span style="font-size: 11px; font-weight: 700; color: {t['text_muted']}; text-transform: uppercase; letter-spacing: 0.08em; white-space: nowrap;">
            Phase {phase_num} · {phase_title}
        </span>
        <div style="flex: 1; height: 1px; background-color: {rule_color}; margin-left: 8px;"></div>
    </div>
    """)
    st.markdown(html, unsafe_allow_html=True)


# Phone-width layout (the pages overflowed sideways at 390 px)
MOBILE_CSS = """
<style>
@media (max-width: 640px) {
    .block-container { padding: 0.8rem 0.75rem 2rem 0.75rem !important; max-width: 100vw !important; }
    .stApp, .main { overflow-x: hidden !important; }
    .command-header-box { padding: 14px !important; }
    .command-header-title { font-size: 1.15rem !important; line-height: 1.3 !important; }
    .command-header-sub { font-size: 0.8rem !important; }
    .tmc-chip { font-size: 0.62rem !important; }
    [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 0.5rem !important; }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
    [data-testid="stHorizontalBlock"] > div[data-testid="column"] { min-width: 100% !important; flex: 1 1 100% !important; }
    img, svg, canvas, iframe, video { max-width: 100% !important; }
    [data-testid="stDataFrame"] { overflow-x: auto !important; }
}
</style>
"""


def apply_theme() -> None:
    """Inject global CSS rules calibrated dynamically to the active theme (Light or Dark)."""
    dark = is_dark_mode()

    if dark:
        css = """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        /* Global Matte Obsidian Canvas */
        .stApp {
            background-color: #0b0f17;
            color: #f1f5f9;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }

        /* Top Streamlit Header */
        header[data-testid="stHeader"] {
            background-color: #0b0f17;
            border-bottom: 1px solid #1f2937;
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background-color: #111827;
            border-right: 1px solid #1f2937;
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3 {
            color: #f8fafc !important;
        }
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span {
            color: #94a3b8;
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
        p, span, label {
            color: #cbd5e1;
        }

        /* Streamlit Default Metrics Styling (Matte Precision Card) */
        div[data-testid="stMetric"] {
            background: #111827;
            border: 1px solid #1f2937;
            border-radius: 10px;
            padding: 16px 20px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
            transition: border-color 0.18s ease, transform 0.18s ease;
        }
        div[data-testid="stMetric"]:hover {
            border-color: rgba(59, 130, 246, 0.4);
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
            border-color: #1f2937 !important;
            margin: 1.5rem 0 !important;
        }

        /* Tabs (Matte Precision Segmented Bar) */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            border-bottom: 1px solid #1f2937;
            padding-bottom: 6px;
            background: transparent;
        }
        .stTabs [data-baseweb="tab"] {
            background: #111827;
            border: 1px solid #1f2937;
            border-radius: 8px;
            padding: 8px 18px;
            color: #94a3b8;
            font-size: 0.88rem;
            font-weight: 600;
            transition: all 0.16s ease;
        }
        .stTabs [data-baseweb="tab"]:hover {
            color: #f8fafc;
            background: #1e293b;
            border-color: #374151;
        }
        .stTabs [aria-selected="true"] {
            background: #1e293b !important;
            color: #f8fafc !important;
            border: 1px solid #3b82f6 !important;
            box-shadow: none !important;
        }

        /* Dataframe Tables */
        /* Native widgets in dark mode (config base theme is light) */
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input,
        div[data-testid="stTextArea"] textarea {
            background-color: #111827 !important;
            color: #f1f5f9 !important;
            border-color: #334155 !important;
        }
        div[data-baseweb="select"] *,
        div[data-baseweb="popover"] li,
        div[data-baseweb="popover"] ul { color: #f1f5f9 !important; }
        div[data-baseweb="popover"] ul,
        div[data-baseweb="popover"] li { background-color: #111827 !important; }
        div[data-testid="stFileUploader"] section {
            background-color: #111827 !important;
            border-color: #334155 !important;
            color: #cbd5e1 !important;
        }
        div[data-testid="stRadio"] label p,
        div[data-testid="stCheckbox"] label p,
        div[data-testid="stWidgetLabel"] p { color: #cbd5e1 !important; }

        /* Streamlit >= 1.5x selectbox/multiselect: a plain div wrapping an <input>
           (no data-baseweb="select" any more, so the rules above stopped matching) */
        [data-testid="stSelectbox"] div:has(> input),
        [data-testid="stMultiSelect"] div:has(> input) {
            background-color: #111827 !important;
            border-color: #334155 !important;
        }
        [data-testid="stSelectbox"] div:has(> input) *,
        [data-testid="stMultiSelect"] div:has(> input) * { color: #f1f5f9 !important; }
        [data-testid="stSelectbox"] div:has(> input) button,
        [data-testid="stMultiSelect"] div:has(> input) button {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
        }
        [role="listbox"], [role="listbox"] [role="option"] {
            background-color: #111827 !important;
            color: #f1f5f9 !important;
        }
        [role="listbox"] [role="option"]:hover,
        [role="listbox"] [aria-selected="true"] { background-color: #1f2937 !important; }
        /* toggle switches: the off-state track (rgba(15,23,42,.2)) vanished on the dark canvas */
        [data-testid="stCheckbox"] label:has(input[role="switch"]:not(:checked)) > span + div {
            background-color: rgba(148, 163, 184, 0.45) !important;
        }
        [data-testid="stFileUploader"] button {
            background-color: #1f2937 !important;
            color: #e5e7eb !important;
            border-color: #334155 !important;
        }
        /* data editor / dataframe cells are drawn on a canvas with the (light) config
           theme; invert them so they read as a dark table */
        [data-testid="stDataFrame"] canvas,
        [data-testid="stDataFrameResizable"] canvas { filter: invert(0.92) hue-rotate(180deg); }

        div[data-testid="stDataFrame"] {
            border: 1px solid #1f2937;
            border-radius: 10px;
            background-color: #111827;
            overflow: hidden;
        }

        /* Studio Card Container */
        .studio-card-container {
            background: #111827;
            border: 1px solid #1f2937;
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 8px;
            min-height: 154px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
            transition: border-color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
        }
        .studio-card-container:hover {
            border-color: #3b82f6;
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(59, 130, 246, 0.14);
        }

        /* Clean Header & Navigation artifacts */
        #MainMenu { visibility: hidden !important; }
        header[data-testid="stHeader"] .stDeployButton,
        [data-testid="stAppDeployButton"] { display: none !important; }  /* Streamlit >= 1.4x */
        footer { visibility: hidden !important; }

        /* Primary Action Buttons (Solid Municipal Cobalt) */
        /* children of the button only inherit the text colour: putting padding,
           border and shadow on every inner element drew nested boxes and could
           push the label out of view */
        div.stButton > button[kind="primary"] *,
        div.stDownloadButton > button[kind="primary"] *,
        button[data-testid="baseButton-primary"] * {
            color: inherit !important;
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding: 0 !important;
        }
        div.stButton > button[kind="primary"],
        div.stDownloadButton > button[kind="primary"],
        button[data-testid="baseButton-primary"] {
            background: #2563eb !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            letter-spacing: 0.01em !important;
            border: 1px solid #3b82f6 !important;
            border-radius: 8px !important;
            padding: 0.5rem 1.2rem !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35) !important;
            text-shadow: 0 1px 2px rgba(0, 0, 0, 0.25) !important;
            transition: background-color 0.16s ease, transform 0.16s ease !important;
        }
        div.stButton > button[kind="primary"]:hover,
        div.stDownloadButton > button[kind="primary"]:hover {
            background: #1d4ed8 !important;
            border-color: #60a5fa !important;
            transform: translateY(-1px) !important;
        }
        div.stButton > button[kind="primary"]:active,
        div.stDownloadButton > button[kind="primary"]:active {
            background: #1e40af !important;
            transform: translateY(0) !important;
        }

        /* Secondary & Ghost Action Buttons */
        div.stButton > button[kind="secondary"],
        div.stDownloadButton > button[kind="secondary"],
        div.stButton > button:not([kind="primary"]),
        div.stDownloadButton > button:not([kind="primary"]) {
            background: #1f2937 !important;
            color: #cbd5e1 !important;
            border: 1px solid #374151 !important;
            border-radius: 8px !important;
            padding: 0.45rem 1rem !important;
            font-weight: 600 !important;
            font-size: 0.82rem !important;
            letter-spacing: 0.02em !important;
            box-shadow: none !important;
            transition: all 0.16s ease !important;
        }
        div.stButton > button[kind="secondary"]:hover,
        div.stDownloadButton > button[kind="secondary"]:hover,
        div.stButton > button:not([kind="primary"]):hover,
        div.stDownloadButton > button:not([kind="primary"]):hover {
            background: rgba(59, 130, 246, 0.12) !important;
            border-color: #3b82f6 !important;
            color: #60a5fa !important;
            box-shadow: 0 0 10px rgba(59, 130, 246, 0.2) !important;
            transform: translateY(-1px) !important;
        }

        /* Alerts and Callouts */
        div[data-testid="stAlert"] {
            background: #111827;
            border: 1px solid #1f2937;
            border-radius: 10px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
        }

        /* Expanders (Accordions) */
        /* Only <details> draws the box; styling the wrapper and <summary> too
           stacked three borders into a "double box" under every expander. */
        div[data-testid="stExpander"] {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
        }
        div[data-testid="stExpander"] summary {
            border: none !important;
            box-shadow: none !important;
            margin: 0 !important;
            border-radius: 10px !important;
        }
        div[data-testid="stExpander"] details {
            background: #111827 !important;
            border: 1px solid #1f2937 !important;
            border-radius: 10px !important;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25) !important;
            margin-bottom: 10px;
            color: #f8fafc !important;
        }
        div[data-testid="stExpander"] summary:hover {
            background: #1e293b !important;
        }
        div[data-testid="stExpander"] summary p,
        div[data-testid="stExpander"] summary span,
        .streamlit-expanderHeader p,
        .streamlit-expanderHeader span {
            color: #f8fafc !important;
            font-weight: 600 !important;
        }
        div[data-testid="stExpander"] summary svg {
            fill: #94a3b8 !important;
        }

        /* Inline Code Pills */
        code {
            background-color: #1e293b !important;
            color: #38bdf8 !important;
            border: 1px solid #334155 !important;
            padding: 2px 6px !important;
            border-radius: 4px !important;
            font-size: 0.82em !important;
        }

        /* Breadcrumbs Bar */
        .tmc-breadcrumbs {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: #111827;
            border: 1px solid #1f2937;
            border-radius: 8px;
            padding: 5px 14px;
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
            background: #111827;
            border: 1px solid #1f2937;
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

        /* Telemetry Pill Chips (Clean Dark Micro Badges) */
        .tmc-chip {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: #1e293b;
            color: #cbd5e1;
            border: 1px solid #1f2937;
            border-radius: 6px;
            padding: 3px 10px;
            font-size: 0.74rem;
            font-family: "JetBrains Mono", Consolas, monospace;
            font-weight: 600;
            letter-spacing: 0.02em;
        }
        .chip-green {
            color: #10b981;
            border-color: rgba(16, 185, 129, 0.25);
            background: rgba(16, 185, 129, 0.12);
        }
        .chip-cyan, .chip-blue, .chip-teal {
            color: #60a5fa;
            border-color: rgba(96, 165, 250, 0.25);
            background: rgba(37, 99, 235, 0.15);
        }
        .chip-amber {
            color: #f59e0b;
            border-color: rgba(245, 158, 11, 0.25);
            background: rgba(245, 158, 11, 0.12);
        }
        .chip-pink, .chip-red {
            color: #ef4444;
            border-color: rgba(239, 68, 68, 0.3);
            background: rgba(239, 68, 68, 0.12);
        }
        </style>
        """
    else:
        css = """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        /* Global Cupertino Clean Porcelain Canvas */
        .stApp {
            background-color: #f8fafc;
            color: #0f172a;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", Roboto, sans-serif;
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

        /* Studio Card Container */
        .studio-card-container {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 8px;
            min-height: 154px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
            transition: border-color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
        }
        .studio-card-container:hover {
            border-color: #3b82f6;
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(59, 130, 246, 0.1);
        }

        /* Clean Header & Navigation artifacts */
        #MainMenu { visibility: hidden !important; }
        header[data-testid="stHeader"] .stDeployButton,
        [data-testid="stAppDeployButton"] { display: none !important; }  /* Streamlit >= 1.4x */
        footer { visibility: hidden !important; }

        /* Primary Action Buttons (Solid Municipal Cobalt) */
        /* children of the button only inherit the text colour: putting padding,
           border and shadow on every inner element drew nested boxes and could
           push the label out of view */
        div.stButton > button[kind="primary"] *,
        div.stDownloadButton > button[kind="primary"] *,
        button[data-testid="baseButton-primary"] * {
            color: inherit !important;
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding: 0 !important;
        }
        div.stButton > button[kind="primary"],
        div.stDownloadButton > button[kind="primary"],
        button[data-testid="baseButton-primary"] {
            background: #2563eb !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            letter-spacing: 0.01em !important;
            border: 1px solid #1d4ed8 !important;
            border-radius: 8px !important;
            padding: 0.5rem 1.2rem !important;
            box-shadow: 0 1px 3px rgba(37, 99, 235, 0.25) !important;
            text-shadow: 0 1px 2px rgba(0, 0, 0, 0.25) !important;
            transition: background-color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease !important;
        }
        div.stButton > button[kind="primary"]:hover,
        div.stDownloadButton > button[kind="primary"]:hover {
            background: #1d4ed8 !important;
            box-shadow: 0 4px 10px rgba(37, 99, 235, 0.35) !important;
            transform: translateY(-1px) !important;
        }
        div.stButton > button[kind="primary"]:active,
        div.stDownloadButton > button[kind="primary"]:active {
            background: #1e40af !important;
            transform: translateY(0) !important;
        }

        /* Secondary & Ghost Action Buttons */
        div.stButton > button[kind="secondary"],
        div.stDownloadButton > button[kind="secondary"],
        div.stButton > button:not([kind="primary"]),
        div.stDownloadButton > button:not([kind="primary"]) {
            background: #ffffff !important;
            color: #334155 !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 8px !important;
            padding: 0.45rem 1rem !important;
            font-weight: 600 !important;
            font-size: 0.82rem !important;
            letter-spacing: 0.02em !important;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04) !important;
            transition: all 0.16s ease !important;
        }
        div.stButton > button[kind="secondary"]:hover,
        div.stDownloadButton > button[kind="secondary"]:hover,
        div.stButton > button:not([kind="primary"]):hover,
        div.stDownloadButton > button:not([kind="primary"]):hover {
            background: #f8fafc !important;
            border-color: #3b82f6 !important;
            color: #2563eb !important;
            box-shadow: 0 2px 6px rgba(59, 130, 246, 0.12) !important;
            transform: translateY(-1px) !important;
        }

        /* Inputs, Selectboxes, Spinbuttons */
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input,
        div[data-testid="stSelectbox"] div[data-baseweb="select"] {
            background-color: #ffffff !important;
            color: #0f172a !important;
            border-color: #cbd5e1 !important;
        }
        div[data-baseweb="select"] * {
            color: #0f172a !important;
        }

        /* Expanders (Accordions) */
        /* Only <details> draws the box; styling the wrapper and <summary> too
           stacked three borders into a "double box" under every expander. */
        div[data-testid="stExpander"] {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
        }
        div[data-testid="stExpander"] summary {
            border: none !important;
            box-shadow: none !important;
            margin: 0 !important;
            border-radius: 10px !important;
        }
        div[data-testid="stExpander"] details {
            background: #ffffff !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03) !important;
            margin-bottom: 10px;
            color: #0f172a !important;
        }
        div[data-testid="stExpander"] summary:hover {
            background: #f8fafc !important;
        }
        div[data-testid="stExpander"] summary p,
        div[data-testid="stExpander"] summary span,
        .streamlit-expanderHeader p,
        .streamlit-expanderHeader span {
            color: #0f172a !important;
            font-weight: 600 !important;
        }
        div[data-testid="stExpander"] summary svg {
            fill: #64748b !important;
        }

        /* Sidebar Toggle Switch Visibility in Light Mode */
        section[data-testid="stSidebar"] [data-testid="stToggle"] [data-testid="stWidgetLabel"] p {
            color: #0f172a !important;
            font-weight: 600 !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stToggle"] label > div[role="switch"] {
            background-color: #cbd5e1 !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stToggle"] label > div[role="switch"][aria-checked="true"] {
            background-color: #2563eb !important;
        }

        /* Inline Code Pills */
        code {
            background-color: #eff6ff !important;
            color: #1d4ed8 !important;
            border: 1px solid #dbeafe !important;
            padding: 2px 6px !important;
            border-radius: 4px !important;
            font-size: 0.82em !important;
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
    st.markdown(MOBILE_CSS, unsafe_allow_html=True)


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
    """Render an authoritative, clean command-center header banner with active theme finish."""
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
    """Return HTML string for an executive metric card adapted to the active theme."""
    dark = is_dark_mode()
    t = get_theme_tokens()

    delta_color = ("#10b981" if dark else "#059669") if delta_positive else ("#ef4444" if dark else "#dc2626")
    delta_html = f'<div style="font-size: 0.72rem; font-weight: 600; color: {delta_color}; margin-top: 4px;">{delta}</div>' if delta else ""
    title_attr = f'title="{help_text}"' if help_text else ""
    has_icon = icon is not None and str(icon).strip() not in ("", "None")
    icon_html = f'<div style="flex-shrink: 0; margin-left: 12px; font-size: 1.25rem; opacity: 0.75;">{icon}</div>' if has_icon else ""
    domain_color = "#60a5fa" if dark else "#2563eb"
    domain_html = f'<div style="font-size: 0.65rem; font-weight: 700; color: {domain_color}; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 3px;">{domain}</div>' if domain else ""

    raw_html = f"""
    <div style="background: {t['card_bg']}; border: {t['card_border']}; border-radius: 12px; padding: 14px 18px; box-shadow: {t['card_shadow']}; min-width: 140px; display: flex; justify-content: space-between; align-items: center;" {title_attr}>
        <div style="min-width: 0; flex: 1;">
            {domain_html}
            <div style="font-size: 0.72rem; font-weight: 700; color: {t['text_muted']}; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                {label}
            </div>
            <div style="font-family: 'JetBrains Mono', 'SF Mono', Consolas, monospace; font-size: 1.55rem; font-weight: 700; color: {t['title_color']}; letter-spacing: -0.02em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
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
    joined_cards = "\n".join(cards_html)
    grid_html = sanitize_html(f"""
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 20px;">
        {joined_cards}
    </div>
    """)
    st.markdown(grid_html, unsafe_allow_html=True)
