"""Record SUMO episodes for the side-by-side controller replay (Studio 04).

Each controller runs the same demand and seed; after every simulated second the
recorder stores every vehicle's x/y position, heading and whether it is halted,
plus the signal state. The JSON is played back in the browser by
app/components/replay.py, so the replay shows real simulation output, not an
animation.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Optional

import numpy as np

from src.rl.evaluate import trip_delay_metrics
from src.sumo.env import SumoIntersectionEnv

HALT_SPEED_MPS = 0.1  # SUMO's own halting threshold


class RecordingEnv(SumoIntersectionEnv):
    """SumoIntersectionEnv that keeps a per-second trace of the simulation."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.frames: list[dict] = []
        self._signal = "ns_green"

    def _apply(self, key: str) -> None:
        super()._apply(key)
        self._signal = key

    def reset(self, *, seed: Optional[int] = None, options=None):
        self.frames = []
        return super().reset(seed=seed, options=options)

    def _sim_second(self) -> None:
        super()._sim_second()
        vt = self.conn.vehicle
        cars = []
        for vid in vt.getIDList():
            x, y = vt.getPosition(vid)
            cars.append([round(x, 1), round(y, 1), round(vt.getAngle(vid)),
                         int(vt.getSpeed(vid) < HALT_SPEED_MPS)])
        self.frames.append({
            "t": round(self._sim_time, 1),
            "signal": self._signal,
            "cars": cars,
            "queue": int(self._queues().sum()),
            "pending": len(self.conn.simulation.getPendingVehicles()),
        })


def record_episode(controller, demand: dict[str, float], seed: int = 42, duration: float = 600.0,
                   delta_time: float = 5.0, workdir: Optional[Path] = None) -> dict:
    """Run one episode and return its trace plus the trip-delay metrics."""
    workdir = Path(workdir or tempfile.mkdtemp(prefix="sumo_replay_"))
    name = getattr(controller, "name", controller.__class__.__name__)
    slug = "".join(c if c.isalnum() else "_" for c in name)
    env = RecordingEnv(
        demand=demand, duration=duration, seed=seed, delta_time=delta_time,
        label=f"replay_{slug}_{workdir.name}", tripinfo_path=str(workdir / f"{slug}_{seed}.xml"),
        out_dir=workdir / "net", **getattr(controller, "env_kwargs", {}),
    )
    try:
        obs, _ = env.reset(seed=seed)
        controller.reset()
        bounds = [round(float(v), 1) for v in np.ravel(env.conn.simulation.getNetBoundary())]
        switches = 0
        while True:
            obs, _, terminated, truncated, info = env.step(controller.act(env, obs))
            switches += int(info.get("switched", False))
            if terminated or truncated:
                break
        frames = env.frames
        env.close()  # flush tripinfo
        trips = trip_delay_metrics(env.tripinfo_path)
    finally:
        env.close()
    queues = [f["queue"] for f in frames]
    return {
        "controller": name,
        "seed": seed,
        "demand": demand,
        "duration_s": duration,
        "bounds": bounds,
        "switches": switches,
        "mean_queue": round(float(np.mean(queues)), 2) if queues else 0.0,
        "mean_delay_s": round(float(trips.get("mean_delay_s", 0.0)), 2),
        "generated": trips.get("generated", 0),
        "unfinished": trips.get("unfinished", 0),
        "frames": frames,
    }


def save_replay(traces: list[dict], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"traces": traces}, separators=(",", ":")), encoding="utf-8")
    return path
