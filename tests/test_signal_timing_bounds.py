"""Signal-timing maths regressions (tracker H4, H6, H7, M6, M10, L3)."""

from __future__ import annotations

import numpy as np
import pytest

from src import config
from src.decision.delay import webster_delay
from src.decision.dual_regime import DualRegimeOptimizer
from src.decision.intersection import load_intersection
from src.decision.webster import allocate_greens, optimize, webster_greens

INTER = load_intersection(config.ROOT / "configs" / "intersections" / "default.json")
MIN_G, MAX_G = config.MIN_GREEN, config.MAX_GREEN


def _within(greens):
    return all(MIN_G - 1e-9 <= g <= MAX_G + 1e-9 for g in greens.values())


# ---------------- H4: delay must rise with saturation ----------------
def test_delay_never_decreases_as_saturation_grows():
    prev = 0.0
    for x in np.linspace(0.05, 5.0, 300):
        d, _, _ = webster_delay(90.0, 45.0, x * 0.5 * 1800.0, 1800.0)
        assert d >= prev - 1e-6, (x, d, prev)  # was 132.7 s at x=1 but 46.2 s at x=5
        prev = d


# ---------------- H6 / M6: greens within [min, max] ----------------
@pytest.mark.parametrize("ratios", [
    {"P1": 0.42, "P2": 0.42},                      # regime 1 at Y=0.84 gave 90.6 s
    {"P1": 0.9, "P2": 0.01},                       # gave 97.5 s
    {"P1": 0.5, "P2": 0.4},                        # regime 2 gave 91.5 s
    {"P1": 0.65, "P2": 0.55},                      # regime 3 gave 94 s
    {"P1": 1.2, "P2": 0.3},
])
def test_dual_regime_greens_respect_limits_and_fill_cycle(ratios):
    plan = DualRegimeOptimizer().optimize(INTER, ratios)
    assert _within(plan.green), plan.green
    assert sum(plan.green.values()) == pytest.approx(plan.cycle - plan.lost_time)


def test_many_phases_keep_min_green():
    """7 phases at y=0.01 got 3.2 s each; the cycle must grow to fit n * min_green."""
    ratios = {f"P{i}": 0.01 for i in range(7)}
    plan = optimize(INTER, ratios)
    assert _within(plan.green), plan.green
    assert plan.cycle >= plan.lost_time + 7 * MIN_G - 1e-9


def test_residual_is_not_dumped_on_one_phase():
    """4 phases at C=40: one phase got 3 s because the residual went to it."""
    g = webster_greens({"a": 0.5, "b": 0.01, "c": 0.01, "d": 0.01}, cycle=40.0 + 4 * MIN_G, lost_time=8.0)
    assert _within(g), g
    g2 = allocate_greens({"a": 1.0, "b": 0.0}, available=200.0)
    assert g2 == {"a": MAX_G, "b": MAX_G}  # infeasible above n*max -> capped, never above max


# ---------------- H7: no worse than the fixed plan; cycle monotone ----------------
def test_oversaturated_plan_not_worse_than_fixed_on_balanced_demand():
    """Old regime 3 metered the minor phase to 18 s: at a 50/50 split x reached 2.47."""
    ratios = {"P1": 0.485, "P2": 0.485}  # Y = 0.97
    plan = DualRegimeOptimizer().optimize(INTER, ratios)
    sat = 1900.0 * 2
    q = {p: y * sat for p, y in ratios.items()}
    plan_d = sum(webster_delay(plan.cycle, plan.green[p], q[p], sat)[0] * q[p] for p in q) / sum(q.values())
    fixed_c, fixed_g = 90.0, (90.0 - plan.lost_time) / 2
    fixed_d = sum(webster_delay(fixed_c, fixed_g, q[p], sat)[0] * q[p] for p in q) / sum(q.values())
    assert plan_d <= fixed_d + 1e-6, (plan_d, fixed_d)
    x = [ratios[p] * plan.cycle / plan.green[p] for p in ratios]
    assert max(x) < 1.2


def test_cycle_never_shrinks_as_demand_grows():
    """At Y=0.85 the cycle fell from 113 s to a fixed 108 s."""
    opt = DualRegimeOptimizer()
    prev = 0.0
    for Y in np.linspace(0.1, 1.3, 121):
        c = opt.optimize(INTER, {"P1": Y * 0.6, "P2": Y * 0.4}).cycle
        assert c >= prev - 1e-9, (Y, c, prev)
        prev = c


# ---------------- M10: one definition of oversaturated ----------------
@pytest.mark.parametrize("Y", [0.5, 0.8, 0.9, 0.94, 0.96, 0.97, 0.99, 1.0, 1.1])
def test_oversaturation_flag_agrees_between_optimisers(Y):
    ratios = {"P1": Y * 0.55, "P2": Y * 0.45}
    a = optimize(INTER, ratios)
    b = DualRegimeOptimizer().optimize(INTER, ratios)
    expected = lambda plan: Y >= 1 or any(ratios[p] * plan.cycle / plan.green[p] >= 1 for p in ratios)  # noqa: E731
    assert a.oversaturated == expected(a)
    assert b.oversaturated == expected(b)


# ---------------- L3: clear error on empty input ----------------
def test_empty_flow_ratios_raise_clear_error():
    with pytest.raises(ValueError):
        optimize(INTER, {})
    with pytest.raises(ValueError):
        DualRegimeOptimizer().optimize(INTER, {})


def test_allocation_property_random():
    """Bounded allocation: always within [min, max] and sums to the available time."""
    import random

    rng = random.Random(0)
    for _ in range(3000):
        n = rng.randint(1, 8)
        w = {i: rng.choice([0.0, rng.random(), rng.random() * 10]) for i in range(n)}
        a = rng.uniform(n * MIN_G, n * MAX_G)
        g = allocate_greens(w, a)
        assert sum(g.values()) == pytest.approx(a, abs=1e-6)
        assert _within(g)


# ---------------- H8 / H9: presets ----------------
def test_fourway_preset_uses_all_four_approaches():
    """South/West flows were dropped: P1/P2 only looked at North/East."""
    from src.analysis.flow import flows_by_phase

    four = load_intersection(config.ROOT / "configs" / "intersections" / "fourway_crossroad.json")
    flows = flows_by_phase(four, {"North": 0.0, "South": 900.0, "East": 0.0, "West": 600.0})
    assert flows["P1"] == pytest.approx(900.0) and flows["P2"] == pytest.approx(600.0)
    # critical approach wins, not the sum
    flows = flows_by_phase(four, {"North": 300.0, "South": 900.0, "East": 600.0, "West": 100.0})
    assert flows["P1"] == pytest.approx(900.0) and flows["P2"] == pytest.approx(600.0)


@pytest.mark.parametrize("name", ["default", "fourway_crossroad", "single_road", "t_junction", "twoway_corridor"])
def test_every_preset_produces_a_plan(name):
    """single_road had lost_time 0 and crashed the plan."""
    inter = load_intersection(config.ROOT / "configs" / "intersections" / f"{name}.json")
    ratios = {p.id: 0.2 for p in inter.phases}
    plan = DualRegimeOptimizer().optimize(inter, ratios)
    assert plan.cycle > 0 and _within(plan.green)
    assert optimize(inter, ratios).cycle > 0


def test_every_configured_fixed_plan_fits_its_cycle():
    """default.json had 42 + 42 s green + 8 s lost time in a 90 s cycle (92 s)."""
    from pathlib import Path

    from src.decision.intersection import load_intersection

    for f in sorted((Path(__file__).resolve().parents[1] / "configs" / "intersections").glob("*.json")):
        i = load_intersection(f)  # raises on an infeasible plan
        if i.fixed_plan is not None:
            assert sum(i.fixed_plan.green.values()) + i.total_lost_time <= i.fixed_plan.cycle + 1e-6, f.name
