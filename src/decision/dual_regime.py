"""Dual-Regime Optimization Engine (Webster vs. Anti-Spillback Bottleneck Gating).

Solves Flaw #5: Webster's equation breakdown under heavy / rush-hour traffic
(Y >= 0.85), where infinite or negative cycles would be produced.

Operates across 3 distinct ITS regimes:
1. Regime 1 (Y < 0.85): Undersaturated -> Delay-minimizing Webster optimal cycle & green splits.
2. Regime 2 (0.85 <= Y < 0.95): Near-Capacity -> Webster cycle clamped to C_max,
   greens proportional to flow ratio (equal degree of saturation). The cycle is
   continuous with regime 1 and never shrinks as demand grows.
3. Regime 3 (Y >= 0.95): Oversaturated -> cycle locked to C_max (smallest lost-time
   fraction, highest capacity) and greens split to equalise the degree of
   saturation, which minimises the worst approach's x. (An earlier version metered
   every non-bottleneck phase to 18 s, which pushed those approaches to x > 2 and
   made the plan worse than fixed time.)

In every regime greens respect [min_green, max_green] (bounded allocation) and the
cycle is long enough for every phase's minimum green. `oversaturated` means Y >= 1
or some phase has x >= 1 under the chosen plan.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from src import config
from src.decision.intersection import Intersection, SignalPlan
from src.decision.webster import (
    allocate_greens,
    degrees_of_saturation,
    feasible_cycle,
    is_oversaturated,
    webster_cycle,
)


class OptimizationRegime(Enum):
    UNDERSATURATED_WEBSTER = "Undersaturated (Webster Delay-Minimization)"
    NEAR_CAPACITY = "Near-Capacity (Equalized Saturation Splits)"
    OVERSATURATED_GATING = "Oversaturated (Anti-Spillback Bottleneck Gating)"


@dataclass
class DualRegimePlan(SignalPlan):
    """Extended SignalPlan with regime classification and anti-spillback telemetry."""
    regime: OptimizationRegime = OptimizationRegime.UNDERSATURATED_WEBSTER
    bottleneck_phase: Optional[str] = None
    metered_phases: list[str] = field(default_factory=list)
    regime_rationale: str = ""


class DualRegimeOptimizer:
    """Intelligently transitions between delay-minimization and spillback gating."""

    def __init__(
        self,
        min_cycle: float = config.MIN_CYCLE,
        max_cycle: float = config.MAX_CYCLE,
        min_green: float = config.MIN_GREEN,
        max_green: float = config.MAX_GREEN,
        regime1_threshold: float = 0.85,
        regime2_threshold: float = 0.95,
    ):
        self.min_cycle = min_cycle
        self.max_cycle = max_cycle
        self.min_green = min_green
        self.max_green = max_green
        self.regime1_threshold = regime1_threshold
        self.regime2_threshold = regime2_threshold

    def optimize(
        self,
        intersection: Intersection,
        flow_ratios: dict[str, float],
        halted_queues_pcu: Optional[dict[str, float]] = None,
    ) -> DualRegimePlan:
        if not flow_ratios:
            raise ValueError("at least one phase flow ratio is required")
        lost_time = intersection.total_lost_time
        Y = float(sum(flow_ratios.values()))
        n = len(flow_ratios)
        bottleneck_p = max(flow_ratios, key=flow_ratios.get)

        if Y < self.regime1_threshold:
            regime = OptimizationRegime.UNDERSATURATED_WEBSTER
            cycle, _ = webster_cycle(Y, lost_time, self.min_cycle, self.max_cycle)
        elif Y < self.regime2_threshold:
            regime = OptimizationRegime.NEAR_CAPACITY
            cycle, _ = webster_cycle(Y, lost_time, self.min_cycle, self.max_cycle)  # clamped to C_max
        else:
            regime = OptimizationRegime.OVERSATURATED_GATING
            cycle = self.max_cycle

        cycle = feasible_cycle(cycle, lost_time, n, self.min_green, self.max_green)
        greens = allocate_greens(flow_ratios, max(0.0, cycle - lost_time), self.min_green, self.max_green)
        over = is_oversaturated(flow_ratios, cycle, greens)
        x = degrees_of_saturation(flow_ratios, cycle, greens)
        x_max = max(x.values())

        if regime == OptimizationRegime.UNDERSATURATED_WEBSTER:
            why = (f"Undersaturated (Y={Y:.3f} < {self.regime1_threshold}). Webster cycle {cycle:.1f}s "
                   f"minimises average delay; greens proportional to flow ratios.")
        elif regime == OptimizationRegime.NEAR_CAPACITY:
            why = (f"Near capacity (Y={Y:.3f}). Webster cycle clamped to {cycle:.1f}s; greens equalise the "
                   f"degree of saturation (max x = {x_max:.2f}).")
        else:
            why = (f"Oversaturated (Y={Y:.3f} >= {self.regime2_threshold}). Cycle locked at {cycle:.0f}s for the "
                   f"smallest lost-time fraction; greens equalise saturation so no approach is starved "
                   f"(max x = {x_max:.2f}). Bottleneck phase: '{bottleneck_p}'.")

        return DualRegimePlan(
            cycle=cycle,
            green=greens,
            lost_time=lost_time,
            critical_flow_ratio=Y,
            oversaturated=over,
            regime=regime,
            bottleneck_phase=bottleneck_p,
            metered_phases=[],
            regime_rationale=why,
        )
