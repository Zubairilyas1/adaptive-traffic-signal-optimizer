"""Webster's optimal signal-timing method.

References (cite in the report):
    Webster, F.V. (1958) "Traffic Signal Settings", Road Research Technical
    Paper No. 39, HMSO, London.

Cycle length:      Co = (1.5 * L + 5) / (1 - Y)
Green allocation:  g_i = (y_i / Y) * (Co - L)
where Y = sum of critical flow ratios y_i = q_i / s_i, and L = total lost time.

This is an established traffic-engineering method, not an original contribution.
The project's contribution is the camera-based PCU queue estimation that
produces q_i, and the end-to-end integration.
"""

from __future__ import annotations

from src import config
from src.decision.intersection import Intersection, SignalPlan


def webster_cycle(
    critical_flow_ratio: float,
    lost_time: float,
    min_cycle: float = config.MIN_CYCLE,
    max_cycle: float = config.MAX_CYCLE,
) -> tuple[float, bool]:
    """Return (cycle_seconds, oversaturated).

    When Y >= 1 the intersection is oversaturated and no finite optimal cycle
    exists; the practical maximum is returned and the flag is set.
    """
    if lost_time <= 0:
        raise ValueError("lost_time must be positive")
    if critical_flow_ratio >= 1.0:
        return max_cycle, True
    if critical_flow_ratio < 0:
        raise ValueError("critical_flow_ratio must be non-negative")

    cycle = (1.5 * lost_time + 5.0) / (1.0 - critical_flow_ratio)
    cycle = max(min_cycle, min(max_cycle, cycle))
    return cycle, False


def allocate_greens(
    weights: dict[str, float],
    available: float,
    min_green: float = config.MIN_GREEN,
    max_green: float = config.MAX_GREEN,
) -> dict[str, float]:
    """Split `available` seconds in proportion to `weights`, within [min_green, max_green].

    Bounded proportional allocation ("water filling"): phases that would fall below
    the minimum or above the maximum are pinned there, and the rest of the time is
    re-split among the remaining phases in proportion to their weights; repeat until
    no phase violates a bound. The result sums to `available` whenever that is
    feasible (n*min_green <= available <= n*max_green). The old one-shot clamp
    pushed the residual back onto a phase and broke the limits it had just enforced.
    """
    if not weights:
        raise ValueError("at least one phase is required")
    n = len(weights)
    if available < n * min_green - 1e-9:  # infeasible: every phase keeps its minimum
        return {pid: float(min_green) for pid in weights}
    if available > n * max_green + 1e-9:  # infeasible: every phase capped
        return {pid: float(max_green) for pid in weights}
    w = {pid: max(0.0, float(v)) for pid, v in weights.items()}
    wmax = max(w.values())
    if wmax <= 0:
        w = {pid: 1.0 for pid in weights}
        wmax = 1.0
    # zero-demand phases get a tiny weight so they can still absorb spare time
    w = {pid: max(v, 1e-9 * wmax) for pid, v in w.items()}

    def total(k: float) -> float:
        return sum(min(max_green, max(min_green, k * v)) for v in w.values())

    # sum(clamp(k * w_i)) is continuous and non-decreasing in k: bisect for = available
    lo, hi = 0.0, 1.0
    while total(hi) < available and hi < 1e30:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if total(mid) < available:
            lo = mid
        else:
            hi = mid
    return {pid: min(max_green, max(min_green, hi * v)) for pid, v in w.items()}


def feasible_cycle(cycle: float, lost_time: float, n_phases: int,
                   min_green: float = config.MIN_GREEN, max_green: float = config.MAX_GREEN) -> float:
    """Adjust a cycle so every phase can get at least min_green and at most max_green.

    Minimum green is a safety requirement, so it wins over the configured maximum cycle.
    """
    cycle = min(cycle, lost_time + n_phases * max_green)
    return max(cycle, lost_time + n_phases * min_green)


def degrees_of_saturation(flow_ratios: dict[str, float], cycle: float, greens: dict[str, float]) -> dict[str, float]:
    """x_i = y_i * C / g_i for each phase."""
    return {pid: (y * cycle / greens[pid] if greens.get(pid, 0) > 0 else float("inf"))
            for pid, y in flow_ratios.items()}


def is_oversaturated(flow_ratios: dict[str, float], cycle: float, greens: dict[str, float]) -> bool:
    """Oversaturated if Y >= 1 or any phase has x >= 1 under the chosen plan."""
    if sum(flow_ratios.values()) >= 1.0:
        return True
    return any(x >= 1.0 for x in degrees_of_saturation(flow_ratios, cycle, greens).values())


def webster_greens(
    flow_ratios: dict[str, float],
    cycle: float,
    lost_time: float,
    min_green: float = config.MIN_GREEN,
    max_green: float = config.MAX_GREEN,
) -> dict[str, float]:
    """Allocate effective green per phase in proportion to flow ratio, within limits."""
    return allocate_greens(flow_ratios, max(0.0, cycle - lost_time), min_green, max_green)


def optimize(
    intersection: Intersection,
    flow_ratios: dict[str, float],
    min_cycle: float = config.MIN_CYCLE,
    max_cycle: float = config.MAX_CYCLE,
    min_green: float = config.MIN_GREEN,
    max_green: float = config.MAX_GREEN,
) -> SignalPlan:
    """Produce an optimal Webster plan from per-phase flow ratios."""
    if not flow_ratios:
        raise ValueError("at least one phase flow ratio is required")
    lost_time = intersection.total_lost_time
    Y = sum(flow_ratios.values())

    cycle, _ = webster_cycle(Y, lost_time, min_cycle, max_cycle)
    cycle = feasible_cycle(cycle, lost_time, len(flow_ratios), min_green, max_green)
    greens = webster_greens(flow_ratios, cycle, lost_time, min_green, max_green)
    oversaturated = is_oversaturated(flow_ratios, cycle, greens)

    return SignalPlan(
        cycle=cycle,
        green=greens,
        lost_time=lost_time,
        critical_flow_ratio=Y,
        method="webster",
        oversaturated=oversaturated,
    )
