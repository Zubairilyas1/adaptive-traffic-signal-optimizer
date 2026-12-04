"""Evaluate controllers on the SUMO intersection and collect traffic metrics.

Metrics
-------
avg_queue      : mean total halting vehicles across the episode
finished       : vehicles that completed their trip (from tripinfo)
throughput     : legacy count; getArrivedNumber() read once per action step, so
                 it only sees arrivals in the last simulated second of each
                 delta_time window and undercounts. Use ``finished``.
mean_delay_s   : mean per-vehicle delay = timeLoss + departDelay over ALL vehicles
                 generated (finished and unfinished), from SUMO tripinfo. This is
                 the headline delay metric: a controller cannot look good by
                 holding vehicles outside the network, because their insertion
                 wait (departDelay) is counted.
unfinished     : vehicles still en route or never inserted at the end
legacy_avg_delay : old proxy, sum of sampled edge waiting times / throughput.
                 Kept only for comparison with earlier reports; it is biased in
                 favour of controllers that serve fewer vehicles.
"""

from __future__ import annotations

import tempfile
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from src.sumo.env import SumoIntersectionEnv


@dataclass
class EpisodeMetrics:
    controller: str
    avg_queue: float
    total_wait: float
    throughput: int
    avg_delay: float  # legacy proxy (see module docstring)
    steps: int
    sim_time: float
    mean_delay_s: float | None = None
    unfinished: int | None = None
    generated: int | None = None
    finished: int | None = None  # true throughput (tripinfo); `throughput` undercounts

    def as_dict(self) -> dict:
        return asdict(self)


def trip_delay_metrics(tripinfo_path: Path | str) -> dict:
    """Per-vehicle delay from a SUMO tripinfo file written with write-unfinished."""
    root = ET.parse(str(tripinfo_path)).getroot()
    delays, unfinished = [], 0
    for t in root.iter("tripinfo"):
        delays.append(float(t.get("timeLoss", 0.0)) + float(t.get("departDelay", 0.0)))
        if t.get("vaporized") or float(t.get("arrival", -1)) < 0:
            unfinished += 1
    return {
        "mean_delay_s": float(np.mean(delays)) if delays else 0.0,
        "unfinished": unfinished,
        "generated": len(delays),
        "finished": len(delays) - unfinished,
    }


def run_episode(env: SumoIntersectionEnv, controller, seed: int = 42) -> EpisodeMetrics:
    obs, _ = env.reset(seed=seed)
    controller.reset()

    q_sum = 0.0
    wait_sum = 0.0
    arrived = 0
    steps = 0

    while True:
        action = controller.act(env, obs)
        obs, _, terminated, truncated, _ = env.step(action)

        q_sum += float(env.raw_queues().sum())
        wait_sum += float(sum(env.conn.edge.getWaitingTime(e) for e in env.incoming_edges))
        arrived += int(env.conn.simulation.getArrivedNumber())
        steps += 1

        if terminated or truncated:
            break

    avg_queue = q_sum / max(steps, 1)
    avg_delay = wait_sum / max(arrived, 1)
    sim_time = env._sim_time

    trip = {}
    if getattr(env, "tripinfo_path", None):
        env.close()  # flush SUMO tripinfo output
        trip = trip_delay_metrics(env.tripinfo_path)

    return EpisodeMetrics(
        controller=getattr(controller, "name", controller.__class__.__name__),
        avg_queue=round(avg_queue, 3),
        total_wait=round(wait_sum, 1),
        throughput=arrived,
        avg_delay=round(avg_delay, 3),
        steps=steps,
        sim_time=sim_time,
        **trip,
    )


def evaluate_controllers(
    controllers: list,
    demand: dict[str, float] | None = None,
    duration: float = 1200.0,
    seeds: list[int] | None = None,
    delta_time: float = 5.0,
) -> list[dict]:
    """Run every controller across seeds; return mean metrics per controller."""
    seeds = seeds or [42]
    results: list[dict] = []

    tmp = Path(tempfile.mkdtemp(prefix="sumo_eval_"))
    for controller in controllers:
        runs = []
        name = getattr(controller, "name", "controller")
        for seed in seeds:
            env = SumoIntersectionEnv(
                demand=demand, duration=duration, seed=seed, delta_time=delta_time,
                label=f"{name.replace(' ', '_')}_{tmp.name}",
                tripinfo_path=str(tmp / f"{name.replace(' ', '_')}_{seed}.xml"),
                # private network/route files: the shared sim/ folder can be rewritten
                # by any other SUMO run (app, tests, training) in the middle of an episode
                out_dir=tmp / "net",
                **getattr(controller, "env_kwargs", {}),
            )
            try:
                runs.append(run_episode(env, controller, seed=seed).as_dict())
            finally:
                env.close()

        empty = [s for s, r in zip(seeds, runs) if r.get("generated") == 0]
        if empty:
            raise RuntimeError(f"{name}: no vehicles generated for seeds {empty} - corrupted SUMO run")
        agg = {"controller": runs[0]["controller"], "runs": len(runs), "seeds": list(seeds)}
        for key in ("avg_queue", "total_wait", "throughput", "avg_delay",
                    "mean_delay_s", "unfinished", "generated", "finished"):
            vals = [r[key] for r in runs if r.get(key) is not None]
            if vals:
                agg[key] = round(float(np.mean(vals)), 3)
        agg["per_seed"] = runs
        results.append(agg)

    return results
