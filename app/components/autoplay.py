"""Play/pause auto-stepping for the step-by-step studios.

A fragment with run_every ticks on a timer; on each timer tick it advances the
simulation once and reruns the page so every panel shows the new state. When the
fragment runs as part of a normal page run (not a timer tick) it only records
that run, so a page refresh never advances the simulation by itself.
"""

from __future__ import annotations

import uuid
from typing import Callable

import streamlit as st


def autoplay(label: str, key: str, step: Callable[[], None], interval_s: float = 1.0) -> bool:
    """Render a toggle; while it is on, call step() every interval_s seconds."""
    playing = st.toggle(label, key=f"{key}_playing",
                        help=f"Advance the simulation automatically every {interval_s:g} s.")
    run_id = uuid.uuid4().hex
    st.session_state[f"{key}_page_run"] = run_id  # new id on every full page run
    if not playing:
        return False

    @st.fragment(run_every=interval_s)
    def _ticker() -> None:
        seen = st.session_state.get(f"{key}_seen_run")
        current = st.session_state.get(f"{key}_page_run")
        if seen == current:      # timer tick after this page run: advance and refresh
            step()
            st.rerun()
        st.session_state[f"{key}_seen_run"] = current

    _ticker()
    return True
