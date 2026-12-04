"""Convert counts to arrival flow rates and flow ratios."""

from __future__ import annotations

from src import config


def pcu_per_hour(pcu: float, window_seconds: float) -> float:
    """Extrapolate a PCU count observed over a window to a PCU/hour rate."""
    if window_seconds <= 0:
        raise ValueError("window_seconds must be positive")
    return pcu * 3600.0 / window_seconds


def flow_ratio(flow_pcu_h: float, saturation_pcu_h: float) -> float:
    """y = q / s."""
    if saturation_pcu_h <= 0:
        raise ValueError("saturation flow must be positive")
    return flow_pcu_h / saturation_pcu_h


def flows_by_phase(
    intersection,
    approach_flow_pcu_h: dict[str, float],
) -> dict[str, float]:
    """Map per-approach arrival flows to per-phase arrival flows.

    When a phase serves several approaches at once (e.g. North + South), Webster
    uses the CRITICAL one: the approach with the highest flow ratio q/s. The phase
    flow is expressed relative to the phase's primary approach, so that
    flow / saturation(primary) equals the critical flow ratio.
    """
    flows: dict[str, float] = {}
    for phase in intersection.phases:
        served = getattr(phase, "all_approaches", (phase.approach,))
        ratios = []
        for a in served:
            appr = intersection.approaches.get(a)
            if appr is None or appr.saturation_flow <= 0:
                continue
            ratios.append(float(approach_flow_pcu_h.get(a, 0.0)) / appr.saturation_flow)
        s_primary = intersection.approaches[phase.approach].saturation_flow
        flows[phase.id] = (max(ratios) if ratios else 0.0) * s_primary
    return flows
