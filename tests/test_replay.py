"""P1: side-by-side SUMO replay (recorder + HTML player)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))


def _sumo_available() -> bool:
    try:
        from src.sumo.env import _ensure_sumo_env

        _ensure_sumo_env()
        return True
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _sumo_available(), reason="SUMO not installed")
def test_recorded_episode_has_one_frame_per_second_with_real_vehicles(tmp_path):
    from src.rl.controllers import FixedTimeController
    from src.sumo.replay import record_episode, save_replay

    tr = record_episode(FixedTimeController(green=20.0), {"N": 1200, "S": 600, "E": 600, "W": 300},
                        seed=7, duration=60.0, workdir=tmp_path)
    assert len(tr["frames"]) == 60
    assert [f["t"] for f in tr["frames"][:3]] == [1.0, 2.0, 3.0]
    assert any(f["cars"] for f in tr["frames"])
    assert {f["signal"] for f in tr["frames"]} >= {"ns_green", "ns_yellow", "all_red", "ew_green"}
    assert tr["generated"] > 0
    out = save_replay([tr], tmp_path / "r.json")
    assert json.loads(out.read_text())["traces"][0]["controller"] == "Fixed-Time"


def test_player_embeds_data_safely():
    from app.components.replay import replay_html

    tr = {"controller": "</script><b>x", "seed": 1, "demand": {}, "duration_s": 1, "switches": 0,
          "mean_delay_s": 0.0, "frames": [{"t": 1.0, "signal": "ns_green", "cars": [], "queue": 0, "pending": 0}]}
    html = replay_html({"traces": [tr]})
    assert html.count("</script>") == 1  # the data cannot close the script tag
    assert "__DATA__" not in html and "__BG__" not in html
