"""Headless renders of the Streamlit app (streamlit.testing AppTest)."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest


def test_sidebar_model_selector_sets_the_detector_used_by_the_studios():
    """F2: the selector wrote 'active_weights_path', which no page read."""
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=180)
    at.run()
    assert not at.exception
    sel = at.sidebar.selectbox[0]
    other = next(o for o in sel.options if o != sel.value)
    sel.select(other).run()
    assert at.session_state["detector_weights"].endswith(
        "yolov8n.pt" if "Baseline" in other else "yolov8n_traffic_best.pt")


def test_rl_studio_does_not_start_sumo_on_page_load():
    """F8: SUMO used to start on page load (15 s, no spinner)."""
    at = AppTest.from_file(str(ROOT / "app" / "studios" / "4_RL_Signal_Control.py"), default_timeout=180)
    at.run()
    assert not at.exception
    assert at.session_state["twin_sync"] is None


def test_no_legacy_pages_directory_next_to_the_entrypoint():
    """F27: with app/pages/ present, Streamlit runs the first session after a server
    start in legacy multipage mode, so opening /video-analysis showed "Page not
    found" (and raw file names) until st.navigation had run once."""
    assert not (ROOT / "app" / "pages").exists()
    from streamlit.runtime.pages_manager import PagesManager  # noqa: F401  (API still present)


def test_altair_field_names_have_no_dots():
    """Vega-Lite reads "AP@0.5" as nested field access, so the per-class AP chart
    rendered axes but no bars. Field names in encodings must not contain '.'."""
    import re

    pat = re.compile(r'alt\.(?:X|Y|Color|Tooltip|Size|Theta|StrokeDash)\("([^"]+)"')
    bad = []
    for f in (ROOT / "app").rglob("*.py"):
        for m in pat.finditer(f.read_text(encoding="utf-8")):
            field = m.group(1).split(":")[0]
            if "." in field:
                bad.append(f"{f.name}: {field}")
    assert not bad, bad
