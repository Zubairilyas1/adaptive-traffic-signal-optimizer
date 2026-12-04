"""Train the PPO signal controller.

Usage
-----
    .\\.venv\\Scripts\\python.exe scripts\\train_rl.py --timesteps 500000
    .\\.venv\\Scripts\\python.exe scripts\\train_rl.py --timesteps 20000   # quick check
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402
from src.rl.train import train_ppo  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train PPO on the SUMO intersection.")
    p.add_argument("--timesteps", type=int, default=500_000)
    p.add_argument("--duration", type=float, default=1200.0)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--n-envs", type=int, default=8)
    p.add_argument("--out", type=Path, default=config.MODELS_DIR / "ppo_traffic_v2")
    p.add_argument("--device", default="cpu")
    p.add_argument("--reward", choices=["delay", "diff_wait", "queue"], default="delay")
    p.add_argument("--obs", choices=["basic", "rich"], default="basic")
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--train-dir", type=Path, default=None, help="logs/checkpoints folder")
    p.add_argument("--norm-reward", action="store_true", help="VecNormalize reward scaling")
    p.add_argument("--init-model", type=Path, default=None, help="continue training this checkpoint")
    p.add_argument("--vec", choices=["subproc", "dummy"], default="subproc",
                   help="dummy = all envs in one process (low memory)")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    print(f"timesteps : {args.timesteps}")
    print(f"duration  : {args.duration}s  device={args.device} (CPU recommended)")
    path = train_ppo(
        timesteps=args.timesteps,
        duration=args.duration,
        seed=args.seed,
        n_envs=args.n_envs,
        out=args.out,
        device=args.device,
        reward_mode=args.reward,
        obs_mode=args.obs,
        gamma=args.gamma,
        train_dir=args.train_dir,
        norm_reward=args.norm_reward,
        init_model=args.init_model,
        vec=args.vec,
    )
    print(f"model -> {path}.zip")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
