"""Record the side-by-side SUMO replay shown in Studio 04.

Runs Fixed-Time, Rule-Based and PPO v2 on the same demand and seed and saves the
per-second vehicle positions to reports/replays/<name>.json.

Usage
-----
    .\\.venv\\Scripts\\python.exe scripts\\record_replays.py --demand stress --seed 42 --duration 600
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config  # noqa: E402
from src.rl.controllers import ActuatedController, FixedTimeController, PPOController  # noqa: E402
from src.sumo.network import DEFAULT_DEMAND  # noqa: E402
from src.sumo.replay import record_episode, save_replay  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--demand", choices=["normal", "stress"], default="stress")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--duration", type=float, default=600.0)
    p.add_argument("--model-v2", type=Path, default=config.MODELS_DIR / "ppo_traffic_v2.zip")
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()

    from stable_baselines3 import PPO

    from src.rl.train import QUEUE_NORM_V2, STRESS_DEMAND

    demand = STRESS_DEMAND if args.demand == "stress" else DEFAULT_DEMAND
    controllers = [
        FixedTimeController(green=30.0),
        ActuatedController(),
        PPOController(PPO.load(str(args.model_v2), device="cpu"), name="PPO v2",
                      queue_norm=QUEUE_NORM_V2, obs_mode="rich"),
    ]
    traces = []
    for c in controllers:
        tr = record_episode(c, demand, seed=args.seed, duration=args.duration)
        print(f"{tr['controller']:<12} mean delay {tr['mean_delay_s']:7.2f} s/veh  mean queue {tr['mean_queue']:6.2f}"
              f"  switches {tr['switches']:3d}  generated {tr['generated']}  unfinished {tr['unfinished']}")
        traces.append(tr)
    out = args.out or (config.ROOT / "reports" / "replays" / f"{args.demand}_seed{args.seed}.json")
    save_replay(traces, out)
    print(f"saved {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
