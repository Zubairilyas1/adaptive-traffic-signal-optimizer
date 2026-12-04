"""Gymnasium environment wrapping a SUMO 2-phase intersection (TraCI).

State  : per-approach halting queue (4) + current phase + elapsed green ratio.
Action : 0 = keep phase, 1 = switch (min-green and yellow enforced).
Reward : negative total halting queue (queue length -> delay proxy).

The environment is the substrate for all three controllers: fixed-time,
rule-based (actuated) and PPO.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from src import config
from src.sumo.network import APPROACHES, build_intersection

try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError:  # pragma: no cover
    gym = None
    spaces = None


def sumo_home() -> str:
    return str(Path(sys.prefix) / "Lib" / "site-packages" / "sumo")


def sumo_binary() -> str:
    return str(Path(sys.prefix) / "Lib" / "site-packages" / "sumo" / "bin" / "sumo.exe")


def _ensure_sumo_env() -> None:
    os.environ.setdefault("SUMO_HOME", sumo_home())
    binp = str(Path(sumo_home()) / "bin")
    if binp not in os.environ.get("PATH", ""):
        os.environ["PATH"] = binp + os.pathsep + os.environ.get("PATH", "")


class SumoIntersectionEnv(gym.Env if gym else object):
    """Two-phase adaptive signal control environment."""

    metadata = {"render_modes": []}

    def __init__(
        self,
        demand: dict[str, float] | None = None,
        duration: float = 1200.0,
        delta_time: float = 5.0,
        min_green: float = 10.0,
        yellow: Optional[float] = None,
        all_red: Optional[float] = None,
        seed: int = 42,
        gui: bool = False,
        label: str = "rl",
        tripinfo_path: Optional[str] = None,
        reward_mode: str = "queue",
        queue_norm: float = 20.0,
        demand_sampler: Optional[Callable[[np.random.Generator], dict[str, float]]] = None,
        randomize_seed: bool = False,
        out_dir: Optional[Path] = None,
        obs_mode: str = "basic",
    ) -> None:
        """
        reward_mode:
            "queue" - legacy: -(halting vehicles on incoming edges) at the end of the step.
            "delay" - minus the vehicle-seconds of delay accrued during the step:
                      every simulated second (including yellow) adds halting vehicles
                      on incoming edges plus vehicles waiting to be inserted. This is
                      the integrand of the evaluation metric (timeLoss + departDelay),
                      so the agent optimises what it is judged on.
        queue_norm: observation scale; queues are clipped to [0, 1] after dividing.
        demand_sampler / randomize_seed: draw a new demand and seed on every reset
            (training-time domain randomisation; evaluation keeps both fixed).
            "diff_wait" - change in the summed accumulated waiting time of vehicles
                      on the incoming edges (sumo-rl formulation): positive when the
                      controller clears waiting vehicles. Centred near zero, so its
                      variance does not scale with the demand level.
        out_dir: private folder for this env's SUMO files (needed for parallel envs).
        obs_mode:
            "basic" - 6 features: 4 halting queues, phase, green elapsed (v1 layout).
            "rich"  - 12 features: 4 halting queues, 4 vehicle counts (moving too),
                      vehicles waiting to be inserted, phase, green elapsed and a
                      can-switch flag (min-green satisfied). Counts are log-scaled,
                      log1p(n)/log1p(500), instead of clipped, so the agent can still
                      tell 60 waiting vehicles from 300 under oversaturation.
        """
        _ensure_sumo_env()
        self.demand = demand
        self.duration = duration
        self.delta_time = delta_time
        self.min_green = min_green
        # ITE clearance intervals (src/decision/clearance.py), rounded UP to whole
        # simulation seconds so they are never shorter than required (4 s / 2 s).
        # Earlier versions used a 3 s yellow and no all-red at all.
        import math
        from src.decision.clearance import DEFAULT_ALL_RED_S, DEFAULT_YELLOW_S
        self.yellow = float(math.ceil(DEFAULT_YELLOW_S if yellow is None else yellow))
        self.all_red = float(math.ceil(DEFAULT_ALL_RED_S if all_red is None else all_red))
        self.seed = seed
        self.gui = gui
        self.label = label
        # When set, SUMO writes per-vehicle trip records (incl. unfinished trips)
        # used for unbiased delay evaluation (timeLoss + departDelay).
        self.tripinfo_path = tripinfo_path
        if obs_mode not in ("basic", "rich"):
            raise ValueError(f"unknown obs_mode {obs_mode!r}")
        self.obs_mode = obs_mode
        self._last_wait = 0.0
        if reward_mode not in ("queue", "delay", "diff_wait"):
            raise ValueError(f"unknown reward_mode {reward_mode!r}")
        self.reward_mode = reward_mode
        self.queue_norm = float(queue_norm)
        self.demand_sampler = demand_sampler
        self.randomize_seed = randomize_seed
        self.out_dir = out_dir
        self._rng = np.random.default_rng(seed)
        self._step_delay = 0.0

        self.cfg = build_intersection(demand=demand, duration=duration, seed=seed, out_dir=out_dir)
        self.approach_ids = list(APPROACHES)
        self.incoming_edges = [APPROACHES[a][0] for a in self.approach_ids]

        if spaces is not None:
            self.action_space = spaces.Discrete(2)
            self.observation_space = spaces.Box(
                low=0.0, high=1.0,
                shape=(len(self.approach_ids) + 2 if obs_mode == "basic" else 2 * len(self.approach_ids) + 4,),
                dtype=np.float32,
            )

        self.conn = None
        self.tls_id: Optional[str] = None
        self.link_is_ns: list[bool] = []
        self._states: dict[str, str] = {}
        self._phase = 0
        self._green_elapsed = 0.0
        self._sim_time = 0.0

    # ---------- state string construction ----------
    def _build_phase_states(self) -> None:
        tls = self.tls_id
        controlled = self.conn.trafficlight.getControlledLinks(tls)
        self.link_is_ns = []
        green_chars = []
        for link in controlled:
            from_lane = link[0][0] if link else ""
            edge, _, lane_idx = from_lane.rpartition("_")
            self.link_is_ns.append(edge[:1] in ("N", "S"))
            # lane 1 carries the left turn, which crosses the opposing through flow:
            # permissive 'g' (must yield), not priority 'G'
            green_chars.append("g" if lane_idx == "1" else "G")
        self._states["ns_green"] = "".join(g if x else "r" for g, x in zip(green_chars, self.link_is_ns))
        self._states["ew_green"] = "".join("r" if x else g for g, x in zip(green_chars, self.link_is_ns))
        self._states["ns_yellow"] = "".join("y" if x else "r" for x in self.link_is_ns)
        self._states["ew_yellow"] = "".join("r" if x else "y" for x in self.link_is_ns)
        self._states["all_red"] = "r" * len(self.link_is_ns)

    def _apply(self, key: str) -> None:
        self.conn.trafficlight.setRedYellowGreenState(self.tls_id, self._states[key])

    # ---------- observation ----------
    def _queues(self) -> np.ndarray:
        q = [self.conn.edge.getLastStepHaltingNumber(edge) for edge in self.incoming_edges]
        return np.asarray(q, dtype=np.float32)

    def _observation(self) -> np.ndarray:
        q = self._queues()
        q_norm = np.clip(q / self.queue_norm, 0.0, 1.0)
        phase = np.float32(self._phase)
        elapsed = np.float32(min(1.0, self._green_elapsed / 60.0))
        if self.obs_mode == "basic":
            return np.concatenate([q_norm, [phase, elapsed]]).astype(np.float32)
        counts = np.asarray([self.conn.edge.getLastStepVehicleNumber(e) for e in self.incoming_edges],
                            dtype=np.float32)
        pending = float(len(self.conn.simulation.getPendingVehicles()))

        def logn(x):
            return np.clip(np.log1p(x) / np.log1p(500.0), 0.0, 1.0)

        return np.concatenate([
            logn(q), logn(counts),
            [logn(pending), phase, elapsed, float(self._green_elapsed >= self.min_green)],
        ]).astype(np.float32)

    def _total_waiting(self) -> float:
        total = 0.0
        for edge in self.incoming_edges:
            for vid in self.conn.edge.getLastStepVehicleIDs(edge):
                total += self.conn.vehicle.getAccumulatedWaitingTime(vid)
        return total

    def _sim_second(self) -> None:
        """Advance one simulated second and accumulate delay for the reward."""
        self.conn.simulationStep()
        self._sim_time += 1.0
        if self.reward_mode == "delay":
            self._step_delay += float(self._queues().sum()) + len(self.conn.simulation.getPendingVehicles())

    def _reward(self) -> float:
        if self.reward_mode == "delay":
            return -self._step_delay / 100.0  # scaled vehicle-seconds of delay this step
        if self.reward_mode == "diff_wait":
            w = self._total_waiting()
            r = (self._last_wait - w) / 100.0
            self._last_wait = w
            return r
        return -float(self._queues().sum())

    # ---------- gym API ----------
    def reset(self, *, seed: Optional[int] = None, options=None):
        if seed is not None:
            self.seed = seed
        elif self.randomize_seed:
            self.seed = int(self._rng.integers(10_000, 2**31 - 1))
        if self.demand_sampler is not None:
            self.demand = self.demand_sampler(self._rng)
        if self.demand_sampler is not None or self.randomize_seed:
            self.cfg = build_intersection(
                demand=self.demand, duration=self.duration, seed=self.seed,
                out_dir=self.out_dir, rebuild=False,
            )
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:  # noqa: BLE001
                pass
            self.conn = None

        cmd = [sumo_binary(), "-c", str(self.cfg), "--no-step-log", "true",
               "--no-warnings", "true", "--time-to-teleport", "-1",
               "--seed", str(self.seed)]
        if self.tripinfo_path:
            cmd += ["--tripinfo-output", str(self.tripinfo_path),
                    "--tripinfo-output.write-unfinished", "true",
                    "--tripinfo-output.write-undeparted", "true"]
        if self.gui:
            cmd[0] = sumo_binary().replace("sumo.exe", "sumo-gui.exe")

        import traci
        # Clean up any pre-existing connection with this label or default to prevent collision
        try:
            old_conn = traci.getConnection(self.label)
            if old_conn is not None:
                old_conn.close()
        except Exception:
            pass
        if self.label == "default":
            try:
                traci.close()
            except Exception:
                pass

        traci.start(cmd, label=self.label)
        self.conn = traci.getConnection(self.label)
        self.tls_id = self.conn.trafficlight.getIDList()[0]
        self._build_phase_states()

        self._phase = 0
        self._green_elapsed = 0.0
        self._sim_time = 0.0
        self._apply("ns_green")
        self.conn.simulationStep()
        self._last_wait = 0.0
        return self._observation(), {}

    def step(self, action: int):
        switched = False
        self._step_delay = 0.0
        if action == 1 and self._green_elapsed >= self.min_green:
            self._apply("ns_yellow" if self._phase == 0 else "ew_yellow")
            for _ in range(int(self.yellow)):
                self._sim_second()
            self._apply("all_red")
            for _ in range(int(self.all_red)):
                self._sim_second()
            self._phase = 1 - self._phase
            self._apply("ns_green" if self._phase == 0 else "ew_green")
            self._green_elapsed = 0.0
            switched = True

        # never run past the configured episode length (last step is shortened)
        n = max(0, min(int(self.delta_time), int(round(self.duration - self._sim_time))))
        for _ in range(n):
            self._sim_second()
        self._green_elapsed += n

        reward = self._reward()
        terminated = self._sim_time >= self.duration
        return self._observation(), reward, terminated, False, {
            "phase": self._phase, "switched": switched, "time": self._sim_time,
        }

    def close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:  # noqa: BLE001
                pass
            self.conn = None

    # ---------- non-RL control helpers ----------
    def raw_queues(self) -> np.ndarray:
        return self._queues()

    @property
    def phase(self) -> int:
        return self._phase

    @property
    def green_elapsed(self) -> float:
        return self._green_elapsed
