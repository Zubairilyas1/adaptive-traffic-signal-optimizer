"""ITE kinematic yellow-change and all-red clearance intervals."""

from __future__ import annotations

import pytest

from src.analysis.preemption import PreemptionCoordinator
from src.decision.clearance import (
    MIN_YELLOW_S,
    ite_all_red_s,
    ite_yellow_s,
)
from src.decision.nema_dual_ring import NEMAPhase, default_timing_configs


def test_ite_yellow_matches_hand_calculation():
    # 50 km/h = 13.89 m/s: Y = 1.0 + 13.89 / (2 * 3.05) = 3.277 s
    assert ite_yellow_s(50.0) == pytest.approx(3.277, abs=0.01)
    # 70 km/h: Y = 1.0 + 19.44 / 6.1 = 4.19 s
    assert ite_yellow_s(70.0) == pytest.approx(4.188, abs=0.01)


def test_ite_yellow_grade_and_bounds():
    assert ite_yellow_s(60.0, grade=-0.04) > ite_yellow_s(60.0) > ite_yellow_s(60.0, grade=0.04)
    assert ite_yellow_s(20.0) == MIN_YELLOW_S  # never below 3 s
    assert ite_yellow_s(150.0) == 6.0           # never above 6 s


def test_ite_all_red_matches_hand_calculation():
    # (20 + 6.1) / 13.89 = 1.879 s
    assert ite_all_red_s(50.0, 20.0) == pytest.approx(1.879, abs=0.01)
    assert ite_all_red_s(50.0, 30.0) > ite_all_red_s(50.0, 20.0)


def test_nema_defaults_are_kinematic_not_hardcoded():
    cfgs = default_timing_configs()
    assert cfgs[NEMAPhase.P2_NB_THROUGH].yellow_change_s == pytest.approx(ite_yellow_s(50.0))
    assert cfgs[NEMAPhase.P2_NB_THROUGH].red_clearance_s == pytest.approx(ite_all_red_s(50.0, 20.0))


def test_preemption_never_shortens_yellow_below_minimum():
    """MUTCD: yellow change must not be shortened during preemption (was 2.5 s)."""
    assert PreemptionCoordinator().yellow_clearance_s >= MIN_YELLOW_S
