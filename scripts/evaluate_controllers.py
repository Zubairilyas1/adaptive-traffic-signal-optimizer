"""Compare Fixed-Time, Rule-Based (actuated) and PPO controllers on SUMO.

Runs each controller on a normal and a highly-unbalanced (stress) demand over
paired seeds (every controller sees the same random demand per seed).

Headline metric: mean per-vehicle delay = timeLoss + departDelay from SUMO
tripinfo, over ALL generated vehicles including unfinished ones, so a
controller cannot look better by keeping vehicles out of the network.
Reductions vs Fixed-Time are reported with a 95% Student-t CI on the paired
per-seed differences.

Usage
-----
    .\\.venv\\Scripts\\python.exe scripts\\evaluate_controllers.py --episodes 10
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402
from src.rl.controllers import (  # noqa: E402
    ActuatedController,
    FixedTimeController,
    PPOController,
)
from src.rl.evaluate import evaluate_controllers  # noqa: E402
from src.sumo.network import DEFAULT_DEMAND  # noqa: E402

STRESS_DEMAND = {"N": 2400, "S": 400, "E": 600, "W": 300}  # highly unbalanced


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Compare signal controllers.")
    p.add_argument("--model", type=Path, default=config.PPO_MODEL.with_suffix(".zip"),
                   help="v1 PPO model (trained with queue_norm=20)")
    p.add_argument("--model-v2", type=Path, default=config.MODELS_DIR / "ppo_traffic_v2.zip",
                   help="v2 PPO model (delay reward, domain randomisation, rich log-scaled obs)")
    p.add_argument("--duration", type=float, default=1200.0)
    p.add_argument("--episodes", type=int, default=10, help="paired seeds per controller")
    return p.parse_args()


def _controllers(model_path: Path, model_v2_path: Path | None = None):
    from src.rl.train import QUEUE_NORM_V2

    controllers = [FixedTimeController(green=30.0), ActuatedController()]
    if model_path.exists():
        from stable_baselines3 import PPO
        controllers.append(PPOController(PPO.load(str(model_path), device="cpu"), name="PPO", queue_norm=20.0))
    if model_v2_path is not None and model_v2_path.exists():
        from stable_baselines3 import PPO
        controllers.append(PPOController(PPO.load(str(model_v2_path), device="cpu"),
                                         name="PPO v2", queue_norm=QUEUE_NORM_V2, obs_mode="rich"))
    return controllers


def _print_table(title: str, results: list[dict]) -> None:
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)
    print(f"{'controller':<14}{'avg_queue':>11}{'delay(s/veh)':>14}{'finished':>10}{'unfinished':>12}")
    for r in results:
        print(f"{r['controller']:<14}{r['avg_queue']:>11.2f}{r['mean_delay_s']:>14.2f}"
              f"{r['finished']:>10.1f}{r['unfinished']:>12.1f}")


def _paired_vs_fixed(results: list[dict], key: str) -> dict[str, dict]:
    """Paired (same seed) reduction of `key` vs Fixed-Time, with 95% t-CI."""
    base = next(r for r in results if r["controller"] == "Fixed-Time")
    b = np.array([run[key] for run in base["per_seed"]], dtype=float)
    out: dict[str, dict] = {}
    for r in results:
        if r["controller"] == "Fixed-Time":
            continue
        t = np.array([run[key] for run in r["per_seed"]], dtype=float)
        d = b - t
        n = len(d)
        half = float(stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)) if n > 1 else float("nan")
        out[r["controller"]] = {
            "baseline_mean": float(b.mean()),
            "controller_mean": float(t.mean()),
            "pct_reduction": float(100.0 * d.mean() / b.mean()),
            "abs_reduction": float(d.mean()),
            "ci95_abs": [float(d.mean() - half), float(d.mean() + half)],
            "n_seeds": n,
        }
    return out


def main() -> int:
    args = parse_args()
    if not args.model.exists():
        print(f"WARNING: PPO model not found at {args.model}; comparing 2 controllers only.")

    seeds = list(range(42, 42 + args.episodes))
    normal = evaluate_controllers(
        _controllers(args.model, args.model_v2), demand=DEFAULT_DEMAND, duration=args.duration, seeds=seeds,
    )
    stress = evaluate_controllers(
        _controllers(args.model, args.model_v2), demand=STRESS_DEMAND, duration=args.duration, seeds=seeds,
    )

    _print_table("NORMAL DEMAND", normal)
    _print_table("STRESS DEMAND (highly unbalanced)", stress)

    paired = {
        "normal": _paired_vs_fixed(normal, "mean_delay_s"),
        "stress": _paired_vs_fixed(stress, "mean_delay_s"),
    }
    print()
    for scen, comp in paired.items():
        for ctrl, c in comp.items():
            lo, hi = c["ci95_abs"]
            print(f"{scen:7s} {ctrl:11s} delay {c['baseline_mean']:7.1f} -> {c['controller_mean']:7.1f} s/veh "
                  f"({c['pct_reduction']:+6.1f}%), 95% CI of reduction [{lo:.1f}, {hi:.1f}] s")
    ppo_normal = paired["normal"].get("PPO", {}).get("pct_reduction")
    ppo_stress = paired["stress"].get("PPO", {}).get("pct_reduction")
    ppo_v2_normal = paired["normal"].get("PPO v2", {}).get("pct_reduction")
    ppo_v2_stress = paired["stress"].get("PPO v2", {}).get("pct_reduction")

    controllers_order = [r["controller"] for r in normal]
    x = np.arange(len(controllers_order))
    width = 0.38  # two demand bars per controller
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for offset, rows, label in ((-width / 2, normal, "normal"), (width / 2, stress, "stress (unbalanced)")):
        means = [next(r["mean_delay_s"] for r in rows if r["controller"] == c) for c in controllers_order]
        errs = [
            stats.sem([run["mean_delay_s"] for run in next(r for r in rows if r["controller"] == c)["per_seed"]])
            * stats.t.ppf(0.975, len(seeds) - 1)
            for c in controllers_order
        ]
        ax.bar(x + offset, means, width, yerr=errs, capsize=4, label=label)
    ax.set_xticks(x)
    ax.set_xticklabels(controllers_order)
    ax.set_ylabel("mean delay incl. insertion wait (s/vehicle)")
    ax.set_title(f"Controller comparison ({len(seeds)} paired seeds, 95% CI)")
    ax.legend()
    fig.tight_layout()
    out_png = config.FIGURES_DIR / "rl_comparison.png"
    fig.savefig(out_png, dpi=140)
    plt.close(fig)

    payload = {
        "normal": normal,
        "stress": stress,
        "ppo_delay_reduction_normal_pct": ppo_normal,
        "ppo_delay_reduction_stress_pct": ppo_stress,
        "ppo_v2_delay_reduction_normal_pct": ppo_v2_normal,
        "ppo_v2_delay_reduction_stress_pct": ppo_v2_stress,
        "paired_vs_fixed_time": paired,
        "delay_metric": "SUMO tripinfo timeLoss + departDelay over all generated vehicles, incl. unfinished and never-inserted ones",
        "seeds": seeds,
        "duration_s": args.duration,
        "normal_demand": DEFAULT_DEMAND,
        "stress_demand": STRESS_DEMAND,
    }
    out_json = config.FIGURES_DIR / "rl_comparison.json"
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nchart   -> {out_png}")
    print(f"summary -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
