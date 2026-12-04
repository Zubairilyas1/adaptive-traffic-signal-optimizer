"""Intersection, approach, phase and signal-plan data models.

Kept separate from the analysis layer so the decision logic can be unit-tested
with synthetic flows and no video.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from src import config


@dataclass(frozen=True)
class Approach:
    id: str
    label: str
    lanes: int = 2

    @property
    def saturation_flow(self) -> float:
        """Approach saturation flow in PCU/hour."""
        return self.lanes * config.SATURATION_FLOW


@dataclass(frozen=True)
class Phase:
    """A signal phase. `approach` is the primary approach; `also` lists further
    approaches that get green at the same time (e.g. North + South)."""

    id: str
    approach: str
    also: tuple[str, ...] = ()

    @property
    def all_approaches(self) -> tuple[str, ...]:
        return (self.approach, *self.also)


@dataclass
class FixedPlan:
    """The intersection's existing (non-adaptive) timing plan."""

    cycle: float
    green: dict[str, float]

    def green_for(self, phase_id: str) -> float:
        return self.green[phase_id]


@dataclass
class Intersection:
    name: str
    approaches: dict[str, Approach]
    phases: list[Phase]
    lost_time_per_phase: float = config.LOST_TIME_PER_PHASE
    fixed_plan: FixedPlan | None = None

    @property
    def total_lost_time(self) -> float:
        return self.lost_time_per_phase * len(self.phases)

    def approach_for_phase(self, phase_id: str) -> Approach:
        for phase in self.phases:
            if phase.id == phase_id:
                return self.approaches[phase.approach]
        raise KeyError(f"Unknown phase: {phase_id}")


@dataclass
class SignalPlan:
    """The recommended adaptive plan produced by Webster's method."""

    cycle: float
    green: dict[str, float]
    lost_time: float
    critical_flow_ratio: float
    method: str = "webster"
    oversaturated: bool = False


def load_intersection(path: Path | str) -> Intersection:
    data = json.loads(Path(path).read_text(encoding="utf-8"))

    approaches = {
        a["id"]: Approach(id=a["id"], label=a.get("label", a["id"]), lanes=int(a.get("lanes", 2)))
        for a in data["approaches"]
    }
    phases = []
    for p in data["phases"]:
        served = list(p.get("approaches") or [p["approach"]])
        primary = p.get("approach", served[0])
        if primary not in served:
            served.insert(0, primary)
        for a in served:
            if a not in approaches:
                raise ValueError(f"phase {p['id']} references unknown approach {a!r}")
        phases.append(Phase(id=p["id"], approach=primary, also=tuple(a for a in served if a != primary)))
    lost = float(data.get("lost_time_per_phase", config.LOST_TIME_PER_PHASE))
    if lost <= 0:
        raise ValueError(f"{path}: lost_time_per_phase must be positive (start-up + clearance), got {lost}")

    fixed = None
    if "fixed_plan" in data:
        fp = data["fixed_plan"]
        fixed = FixedPlan(cycle=float(fp["cycle"]), green={k: float(v) for k, v in fp["green"].items()})
        need = sum(fixed.green.values()) + lost * len(phases)
        if need > fixed.cycle + 1e-6:
            # e.g. default.json had 42 + 42 s of green + 8 s lost time in a 90 s cycle
            raise ValueError(f"{path}: fixed_plan greens + lost time = {need:.1f} s exceed the {fixed.cycle:.1f} s cycle")

    return Intersection(
        name=data.get("name", "intersection"),
        approaches=approaches,
        phases=phases,
        lost_time_per_phase=lost,
        fixed_plan=fixed,
    )
