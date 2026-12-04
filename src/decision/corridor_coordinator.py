"""Multi-Intersection Arterial Corridor Coordination and Green-Wave Engine.

Synchronizes multiple NEMA TS2 Dual-Ring controllers along an arterial corridor:
- Robertson's Platoon Dispersion Formulation (1969)
- Common Cycle Length Coordination (C_common)
- Ideal Progression Offsets (θ_j = d_j / v_prog mod C)
- Dynamic Queue-Clearance Offset Adjustment (θ_j* = θ_j - t_clearance)
- Corridor-Wide Emergency Vehicle Priority Green Wave
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from src.decision.clearance import DEFAULT_ALL_RED_S, DEFAULT_YELLOW_S
from src.decision.nema_dual_ring import (
    NEMADualRingController,
    NEMAPhase,
    PhaseInterval,
    RingBarrierStage,
)

if TYPE_CHECKING:
    from src.sumo.corridor_network import ArterialCorridorConfig

logger = logging.getLogger(__name__)


@dataclass
class RobertsonPlatoonParams:
    """Robertson's Platoon Dispersion parameters (1969)."""

    alpha: float = 0.35  # Dispersion factor (road friction / slope)
    beta: float = 0.80   # Travel time factor (empirical calibration)

    def smoothing_factor(self, travel_time_s: float) -> float:
        """Calculates Robertson's platoon smoothing factor F."""
        if travel_time_s <= 0:
            return 1.0
        return 1.0 / (1.0 + self.alpha * self.beta * travel_time_s)

    def disperse_flow(
        self,
        upstream_flow_vph: float,
        previous_downstream_flow_vph: float,
        travel_time_s: float,
    ) -> float:
        """Computes downstream arrival rate q_t(j) given upstream departure rate q_{t-tau}(i)."""
        f = self.smoothing_factor(travel_time_s)
        return f * upstream_flow_vph + (1.0 - f) * previous_downstream_flow_vph

    def downstream_profile(
        self, upstream_profile: List[float], travel_time_s: float, n_cycles: int = 8
    ) -> List[float]:
        """Periodic downstream arrival profile (1 s bins) for a cyclic upstream profile.

        Robertson: q_d(t) = F * q_u(t - T') + (1 - F) * q_d(t - 1), with T' = beta * T.
        The recursion runs for several cycles so the returned cycle is in
        periodic steady state.
        """
        cycle = len(upstream_profile)
        lag = int(round(self.beta * travel_time_s))
        f = self.smoothing_factor(travel_time_s)
        prev = 0.0
        out: List[float] = [0.0] * cycle
        for t in range(n_cycles * cycle):
            prev = f * upstream_profile[(t - lag) % cycle] + (1.0 - f) * prev
            out[t % cycle] = prev
        return out


DEFAULT_RESULTS_PATH = Path(__file__).resolve().parents[2] / "reports" / "results_summary.json"


def load_measured_corridor_results(path: Path = DEFAULT_RESULTS_PATH) -> Optional[Dict[str, Any]]:
    """Headline corridor KPIs measured in SUMO by scripts/run_corridor_experiment.py.

    Returns None when the experiment has not been run, so the UI can say
    "not measured" instead of displaying invented numbers.
    """
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data["corridor"]["headline"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


@dataclass
class CorridorJunctionStatus:
    """Instantaneous operational snapshot of a single corridor junction."""

    junction_id: str
    name: str
    offset_s: float
    effective_offset_s: float
    ring1_phase: int
    ring1_interval: str
    ring1_elapsed_s: float
    ring2_phase: int
    ring2_interval: str
    ring2_elapsed_s: float
    current_stage: str
    is_coordinated_green: bool
    queue_m: float
    preemption_active: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "junction_id": self.junction_id,
            "name": self.name,
            "offset_s": round(self.offset_s, 1),
            "effective_offset_s": round(self.effective_offset_s, 1),
            "ring1_phase": self.ring1_phase,
            "ring1_interval": self.ring1_interval,
            "ring1_elapsed_s": round(self.ring1_elapsed_s, 1),
            "ring2_phase": self.ring2_phase,
            "ring2_interval": self.ring2_interval,
            "ring2_elapsed_s": round(self.ring2_elapsed_s, 1),
            "current_stage": self.current_stage,
            "is_coordinated_green": self.is_coordinated_green,
            "queue_m": round(self.queue_m, 1),
            "preemption_active": self.preemption_active,
        }


@dataclass
class CorridorTelemetry:
    """Real-time performance and coordination telemetry across the entire arterial corridor."""

    corridor_time_s: float = 0.0
    common_cycle_s: float = 90.0
    cycle_elapsed_s: float = 0.0
    progression_speed_kmh: float = 45.0
    bandwidth_efficiency_pct: float = 0.0
    green_bandwidth_s: float = 0.0
    arrivals_on_green_pct: float = 0.0  # Robertson-predicted, coordinated direction
    # Measured in SUMO (paired seeds); None when the experiment has not been run.
    stops_avoided_pct: Optional[float] = None
    delay_reduction_pct: Optional[float] = None
    corridor_preemption_active: bool = False
    junctions: Dict[str, CorridorJunctionStatus] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "corridor_time_s": round(self.corridor_time_s, 1),
            "common_cycle_s": self.common_cycle_s,
            "cycle_elapsed_s": round(self.cycle_elapsed_s, 1),
            "progression_speed_kmh": self.progression_speed_kmh,
            "bandwidth_efficiency_pct": round(self.bandwidth_efficiency_pct, 1),
            "green_bandwidth_s": round(self.green_bandwidth_s, 1),
            "arrivals_on_green_pct": round(self.arrivals_on_green_pct, 1),
            "stops_avoided_pct": None if self.stops_avoided_pct is None else round(self.stops_avoided_pct, 1),
            "delay_reduction_pct": None if self.delay_reduction_pct is None else round(self.delay_reduction_pct, 1),
            "corridor_preemption_active": self.corridor_preemption_active,
            "junctions": {k: v.to_dict() for k, v in self.junctions.items()},
        }


class CorridorCoordinator:
    """Coordinates 3 NEMA TS2 intersections to establish a continuous arterial green wave."""

    def __init__(
        self,
        config: Optional["ArterialCorridorConfig"] = None,
        platoon_params: Optional[RobertsonPlatoonParams] = None,
        arterial_green_s: float = 33.0,
        measured_results: Optional[Dict[str, Any]] = None,
    ) -> None:
        from src.sumo.corridor_network import ArterialCorridorConfig, default_corridor_junctions
        self.config = config or ArterialCorridorConfig()
        self.platoon_params = platoon_params or RobertsonPlatoonParams()
        self.junction_specs = default_corridor_junctions(self.config)

        # 3 Independent NEMA TS2 controllers
        self.controllers: Dict[str, NEMADualRingController] = {
            j.junction_id: NEMADualRingController() for j in self.junction_specs
        }

        # Progression speed in m/s (45 km/h = 12.5 m/s)
        self.prog_speed_mps = (self.config.progression_speed_kmh * 1000.0) / 3600.0
        self.common_cycle_s = self.config.common_cycle_s
        # Coordinated through green per cycle. 33 s matches the 90 s plan that
        # netconvert compiles for the SUMO corridor (33+3+6+3 per stage).
        self.arterial_green_s = arterial_green_s
        self.measured = measured_results if measured_results is not None else load_measured_corridor_results()

        # Calculate theoretical ideal offsets
        self.theoretical_offsets: Dict[str, float] = self._calculate_ideal_offsets()
        self.effective_offsets: Dict[str, float] = dict(self.theoretical_offsets)

        # Simulation / progression state
        self.corridor_time_s = 0.0
        self._corridor_preemption = False
        self._preemption_target_phase = NEMAPhase.P6_SB_THROUGH
        self._preempt_synced: set = set()
        self.ambulance_speed_mps: float = 20.0  # assumed emergency-vehicle speed (72 km/h)
        self._preemption_countdown: Dict[str, float] = {}

    def _calculate_ideal_offsets(self) -> Dict[str, float]:
        """Calculates theoretical progression offsets for Southbound green wave (J1 -> J2 -> J3)."""
        offsets: Dict[str, float] = {}
        cumulative_dist = 0.0

        for i, j in enumerate(self.junction_specs):
            if i == 0:
                offsets[j.junction_id] = 0.0
            else:
                prev_j = self.junction_specs[i - 1]
                cumulative_dist += prev_j.distance_to_next_m
                travel_time = cumulative_dist / self.prog_speed_mps
                offsets[j.junction_id] = travel_time % self.common_cycle_s

        return offsets

    def _travel_times_s(self) -> Dict[str, float]:
        """Cumulative design-speed travel time from J1 to each junction."""
        out: Dict[str, float] = {}
        cum = 0.0
        for i, j in enumerate(self.junction_specs):
            if i > 0:
                cum += self.junction_specs[i - 1].distance_to_next_m
            out[j.junction_id] = cum / self.prog_speed_mps
        return out

    def progression_bandwidth_s(self, offsets: Optional[Dict[str, float]] = None, resolution_s: float = 0.1) -> float:
        """Through-band width (s) for the coordinated direction.

        A vehicle passing J1 at cycle time t reaches junction j at t + tt_j. It
        rides the band iff it meets green at every junction:
            ((t + tt_j - theta_j) mod C) < g   for all j.
        The bandwidth is the measure of such t over one cycle.
        """
        offs = offsets or self.effective_offsets
        tts = self._travel_times_s()
        c, g = self.common_cycle_s, self.arterial_green_s
        steps = int(round(c / resolution_s))
        inside = 0
        for k in range(steps):
            t = k * resolution_s
            if all(((t + tts[jid] - offs[jid]) % c) < g for jid in tts):
                inside += 1
        return inside * resolution_s

    def predicted_arrivals_on_green_pct(self, offsets: Optional[Dict[str, float]] = None) -> float:
        """Robertson-predicted share of platoon arrivals that meet green, averaged over links.

        Each link (j-1 -> j) receives a rectangular platoon discharged during the
        upstream green, dispersed by Robertson's model over the link travel time.
        """
        offs = offsets or self.effective_offsets
        c = int(round(self.common_cycle_s))
        g = self.arterial_green_s
        shares: List[float] = []
        for up, down in zip(self.junction_specs[:-1], self.junction_specs[1:]):
            tt = up.distance_to_next_m / self.prog_speed_mps
            upstream = [1.0 if ((t - offs[up.junction_id]) % c) < g else 0.0 for t in range(c)]
            arrivals = self.platoon_params.downstream_profile(upstream, tt)
            on_green = sum(a for t, a in enumerate(arrivals) if ((t - offs[down.junction_id]) % c) < g)
            total = sum(arrivals)
            shares.append(100.0 * on_green / total if total > 0 else 0.0)
        return sum(shares) / len(shares) if shares else 0.0

    def compute_queue_clearance_adjustment(self, junction_id: str, queue_m: float) -> float:
        """Calculates offset decrement (seconds) required to flush stopped residual queues.

        Formula:
            num_vehicles = queue_m / 5.0m
            t_clearance = num_vehicles * 1.9s (saturation headway)
        """
        if queue_m <= 0:
            return 0.0
        veh_count = queue_m / 5.0
        t_clearance = veh_count * 1.9
        # Bound clearance adjustment to at most 18 seconds to preserve stage balance
        return min(18.0, t_clearance)

    def trigger_corridor_preemption(self, target_phase: NEMAPhase = NEMAPhase.P6_SB_THROUGH) -> None:
        """Initiates an emergency green wave ripple across the entire corridor."""
        self._corridor_preemption = True
        self._preemption_target_phase = target_phase

        # Calculate expected arrival time at each junction to trigger preemption dynamically
        cum_dist = 0.0
        amb_speed_mps = self.ambulance_speed_mps
        for i, j in enumerate(self.junction_specs):
            if i == 0:
                self._preemption_countdown[j.junction_id] = 0.0
                self.controllers[j.junction_id].step(0.1, {}, {}, preemption_call=target_phase.value)
            else:
                cum_dist += self.junction_specs[i - 1].distance_to_next_m
                self._preemption_countdown[j.junction_id] = cum_dist / amb_speed_mps

        logger.info(f"CorridorCoordinator: Preemption triggered for {target_phase.name}")

    def clear_corridor_preemption(self) -> None:
        """Cancels corridor emergency preemption across all junctions."""
        self._corridor_preemption = False
        self._preemption_countdown.clear()
        for ctrl in self.controllers.values():
            ctrl.preemption_target = None
        logger.info("CorridorCoordinator: Corridor preemption cleared.")

    # ---------------- coordinated pre-timed plan ----------------
    def _plan_intervals(self) -> list[tuple[float, NEMAPhase, NEMAPhase, PhaseInterval, str]]:
        """(end time in cycle, ring-1 phase, ring-2 phase, interval, stage) for one cycle.

        Arterial (P2/P6) green for arterial_green_s from the offset, then ITE
        yellow and all-red, cross street (P4/P8) green, yellow and all-red.
        """
        y, r = DEFAULT_YELLOW_S, DEFAULT_ALL_RED_S
        g_a = self.arterial_green_s
        g_c = max(0.0, self.common_cycle_s - g_a - 2 * (y + r))
        s1, s2 = RingBarrierStage.STAGE_1_MAJOR_NS.value, RingBarrierStage.STAGE_2_MINOR_EW.value
        art, cross = (NEMAPhase.P2_NB_THROUGH, NEMAPhase.P6_SB_THROUGH), (NEMAPhase.P4_EB_THROUGH, NEMAPhase.P8_WB_THROUGH)
        t, out = 0.0, []
        for dur, (p1, p2), interval, stage in (
            (g_a, art, PhaseInterval.GREEN, s1), (y, art, PhaseInterval.YELLOW_CHANGE, s1),
            (r, art, PhaseInterval.ALL_RED_CLEARANCE, s1), (g_c, cross, PhaseInterval.GREEN, s2),
            (y, cross, PhaseInterval.YELLOW_CHANGE, s2), (r, cross, PhaseInterval.ALL_RED_CLEARANCE, s2),
        ):
            t += dur
            out.append((t, p1, p2, interval, stage))
        return out

    def _plan_state(self, cycle_pos: float):
        """Signal state of the coordinated plan at a position in the cycle."""
        start = 0.0
        for end, p1, p2, interval, stage in self._plan_intervals():
            if cycle_pos < end - 1e-9:
                el = cycle_pos - start
                is_art_green = p1 == NEMAPhase.P2_NB_THROUGH and interval == PhaseInterval.GREEN
                return (p1.value, interval.value, el), (p2.value, interval.value, el), stage, is_art_green
            start = end
        end, p1, p2, interval, stage = self._plan_intervals()[-1]
        return (p1.value, interval.value, 0.0), (p2.value, interval.value, 0.0), stage, False

    def _sync_controller_to_plan(self, ctrl: NEMADualRingController, cycle_pos: float) -> None:
        """Put the junction's NEMA controller in the plan's current state so that an
        emergency preemption starts from what the signal is really showing."""
        start = 0.0
        for end, p1, p2, interval, stage in self._plan_intervals():
            if cycle_pos < end - 1e-9:
                break
            start = end
        ctrl.ring1_phase, ctrl.ring2_phase = p1, p2
        ctrl.ring1_interval = ctrl.ring2_interval = interval
        ctrl.ring1_elapsed_s = ctrl.ring2_elapsed_s = cycle_pos - start
        ctrl.current_stage = RingBarrierStage(stage)

    def step(
        self,
        dt: float,
        junction_queues_m: Optional[Dict[str, float]] = None,
        junction_demands: Optional[Dict[str, Dict[int, bool]]] = None,
    ) -> CorridorTelemetry:
        """Advances all 3 coordinated NEMA TS2 controllers by dt seconds."""
        self.corridor_time_s += dt
        queues = junction_queues_m or {j.junction_id: 0.0 for j in self.junction_specs}
        demands = junction_demands or {
            j.junction_id: {p: True for p in range(1, 9)} for j in self.junction_specs
        }

        # 1. Update dynamic queue clearance offsets
        for j in self.junction_specs:
            jid = j.junction_id
            q_val = queues.get(jid, 0.0)
            t_clear = self.compute_queue_clearance_adjustment(jid, q_val)
            ideal_off = self.theoretical_offsets[jid]
            self.effective_offsets[jid] = (ideal_off - t_clear) % self.common_cycle_s

        # 2. Update Emergency Preemption Ripple
        if self._corridor_preemption:
            for jid, count_s in list(self._preemption_countdown.items()):
                self._preemption_countdown[jid] = count_s - dt
                if self._preemption_countdown[jid] <= 4.0:  # 4s lead time for clearance
                    self.controllers[jid].preemption_target = self._preemption_target_phase

        # 3. Signal state per junction. Normal operation runs the coordinated
        #    pre-timed plan defined by the offsets (the same plan the SUMO corridor
        #    experiment measured); during an emergency preemption the junction's NEMA
        #    controller takes over, starting from the plan's current state.
        junction_statuses: Dict[str, CorridorJunctionStatus] = {}

        for j in self.junction_specs:
            jid = j.junction_id
            ctrl = self.controllers[jid]
            j_calls = demands.get(jid, {p: True for p in range(1, 9)})
            headways = {p: 2.5 for p in range(1, 9)}

            loc_cycle_pos = (self.corridor_time_s - self.effective_offsets[jid]) % self.common_cycle_s
            preempt_call = (
                self._preemption_target_phase.value
                if self._corridor_preemption and self._preemption_countdown.get(jid, 99.0) <= 4.0
                else None
            )

            if preempt_call is not None or ctrl.preemption_target is not None:
                if jid not in self._preempt_synced:
                    self._sync_controller_to_plan(ctrl, loc_cycle_pos)
                    self._preempt_synced.add(jid)
                d = ctrl.step(dt=dt, vehicle_calls=j_calls, headways=headways, preemption_call=preempt_call)
                r1_p, r1_int, r1_el = d.ring1_phase.value, d.ring1_interval.value, d.ring1_elapsed_s
                r2_p, r2_int, r2_el = d.ring2_phase.value, d.ring2_interval.value, d.ring2_elapsed_s
                stage_val = d.current_stage.value
                is_coord_green = (d.ring1_phase == NEMAPhase.P2_NB_THROUGH and d.ring1_interval == PhaseInterval.GREEN
                                  and d.ring2_phase == NEMAPhase.P6_SB_THROUGH and d.ring2_interval == PhaseInterval.GREEN)
            else:
                self._preempt_synced.discard(jid)
                (r1_p, r1_int, r1_el), (r2_p, r2_int, r2_el), stage_val, is_coord_green = self._plan_state(loc_cycle_pos)

            junction_statuses[jid] = CorridorJunctionStatus(
                junction_id=jid,
                name=j.name,
                offset_s=self.theoretical_offsets[jid],
                effective_offset_s=self.effective_offsets[jid],
                ring1_phase=r1_p,
                ring1_interval=r1_int,
                ring1_elapsed_s=r1_el,
                ring2_phase=r2_p,
                ring2_interval=r2_int,
                ring2_elapsed_s=r2_el,
                current_stage=stage_val,
                is_coordinated_green=is_coord_green,
                queue_m=queues.get(jid, 0.0),
                preemption_active=(ctrl.preemption_target is not None),
            )

        cycle_pos = self.corridor_time_s % self.common_cycle_s
        green_bw_s = self.progression_bandwidth_s()
        bw_efficiency = (green_bw_s / self.common_cycle_s) * 100.0
        measured = self.measured or {}

        return CorridorTelemetry(
            corridor_time_s=self.corridor_time_s,
            common_cycle_s=self.common_cycle_s,
            cycle_elapsed_s=cycle_pos,
            progression_speed_kmh=self.config.progression_speed_kmh,
            bandwidth_efficiency_pct=bw_efficiency,
            green_bandwidth_s=green_bw_s,
            arrivals_on_green_pct=self.predicted_arrivals_on_green_pct(),
            stops_avoided_pct=measured.get("stops_reduction_pct"),
            delay_reduction_pct=measured.get("travel_time_reduction_pct"),
            corridor_preemption_active=self._corridor_preemption,
            junctions=junction_statuses,
        )
