"""Plan construction used by the SUMO PCU experiment."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from pcu_sumo_experiment import SCENARIOS, plan_for  # noqa: E402

from src import config  # noqa: E402


def test_cars_only_demand_gives_identical_plans():
    s = SCENARIOS["homogeneous"]
    naive, pcu = plan_for(s, None), plan_for(s, config.PCU_FACTORS)
    assert naive["green_s"] == pcu["green_s"]


def test_pcu_weighting_moves_green_to_heavy_vehicle_phase():
    s = SCENARIOS["mixed"]
    naive, pcu = plan_for(s, None), plan_for(s, config.PCU_FACTORS)
    # N-S carries the buses/trucks: PCU weighting must give P1 more green than naive counting
    assert pcu["green_s"]["P1"] > naive["green_s"]["P1"] + 3.0


def test_calibrated_factors_sit_between_naive_and_literature():
    s = SCENARIOS["mixed"]
    calibrated = {"car": 1.0, "motorcycle": 0.86, "autorickshaw": 0.9, "bus": 1.8, "truck": 1.25}
    g = [plan_for(s, f)["green_s"]["P1"] for f in (None, calibrated, config.PCU_FACTORS)]
    assert g[0] < g[1] < g[2]
