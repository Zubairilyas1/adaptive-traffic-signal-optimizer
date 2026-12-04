"""Measure arterial green-wave coordination in SUMO (replaces hardcoded corridor KPIs).

Experiment
----------
3-junction arterial corridor (src/sumo/corridor_network.py), 90 s common cycle.
Three offset plans are compared on identical random demand (paired by seed):

* ``simultaneous`` - all junctions offset 0 s (uncoordinated default)
* ``random``       - offsets drawn uniformly in [0, C) per seed
* ``green_wave``   - ideal southbound progression offsets theta_j = (d_j / v_p) mod C
                     computed by CorridorCoordinator

Arrivals are Bernoulli per second (SUMO ``probability`` flows), so each seed gives
an independent demand realisation. For every arterial vehicle SUMO's tripinfo
gives travel time (``duration``), number of stops (``waitingCount``) and
``timeLoss``. Paired differences vs. each baseline are reported with a 95%
Student-t confidence interval across seeds.

Usage:
    .venv/Scripts/python scripts/run_corridor_experiment.py --seeds 10 --duration 1800
"""

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scipy import stats  # noqa: E402

from src import config  # noqa: E402
from src.decision.corridor_coordinator import CorridorCoordinator  # noqa: E402
from src.sumo.corridor_network import generate_corridor_network  # noqa: E402
from src.sumo.env import sumo_binary  # noqa: E402

OUT_DIR = ROOT / "runs" / "corridor_experiment"
RESULTS_JSON = config.REPORTS_DIR / "corridor_results.json"
SUMMARY_JSON = config.REPORTS_DIR / "results_summary.json"


def _set_offsets(net_text: str, offsets: dict[str, float]) -> str:
    for jid, off in offsets.items():
        net_text, n = re.subn(
            rf'(<tlLogic id="{jid}"[^>]*?offset=")[^"]*(")',
            rf"\g<1>{off:.1f}\g<2>",
            net_text,
        )
        if n != 1:
            raise RuntimeError(f"tlLogic {jid} not found in network")
    return net_text


def _stochastic_routes(rou_text: str, arterial_vph: float, cross_vph: float) -> str:
    """Set demand and convert vehsPerHour (deterministic spacing) to per-second
    Bernoulli ``probability`` so each seed is an independent demand realisation."""

    def sub(m: re.Match) -> str:
        vph = arterial_vph if m.group(1).startswith("flow_arterial") else cross_vph
        return f'{m.group(0).split("vehsPerHour")[0]}probability="{vph / 3600.0:.5f}"'

    return re.sub(r'<flow id="([^"]+)"[^>]*?vehsPerHour="[\d.]+"', sub, rou_text)


def _arterial_green_s(net_text: str) -> float:
    root = ET.fromstring(net_text)
    tl = root.find("tlLogic")
    return float(tl.findall("phase")[0].get("duration"))


def _run(net: Path, rou: Path, seed: int, end_s: float, tripinfo: Path) -> None:
    cmd = [
        sumo_binary(), "-n", str(net), "-r", str(rou),
        "--seed", str(seed), "--end", str(end_s),
        "--tripinfo-output", str(tripinfo),
        "--no-step-log", "true", "--no-warnings", "true",
        "--time-to-teleport", "-1",
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def _arterial_metrics(tripinfo: Path) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    root = ET.parse(tripinfo).getroot()
    for direction in ("SB", "NB"):
        trips = [t for t in root.iter("tripinfo") if t.get("id", "").startswith(f"flow_arterial_{direction}")]
        if not trips:
            continue
        out[direction] = {
            "n": len(trips),
            "travel_time_s": mean(float(t.get("duration")) for t in trips),
            "stops_per_veh": mean(float(t.get("waitingCount")) for t in trips),
            "time_loss_s": mean(float(t.get("timeLoss")) for t in trips),
            "pct_zero_stops": 100.0 * sum(1 for t in trips if int(t.get("waitingCount")) == 0) / len(trips),
        }
    return out


def _paired(base: list[float], treat: list[float]) -> dict[str, float]:
    """Relative reduction of treat vs base, with 95% t-CI on the paired difference."""
    diffs = [b - t for b, t in zip(base, treat)]
    n = len(diffs)
    d_mean = mean(diffs)
    half = stats.t.ppf(0.975, n - 1) * stdev(diffs) / n ** 0.5 if n > 1 else float("nan")
    b_mean = mean(base)
    return {
        "baseline_mean": b_mean,
        "treatment_mean": mean(treat),
        "abs_reduction": d_mean,
        "ci95_abs": [d_mean - half, d_mean + half],
        "pct_reduction": 100.0 * d_mean / b_mean if b_mean else 0.0,
        "n_seeds": n,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--duration", type=float, default=1800.0, help="demand window (s)")
    ap.add_argument("--first-seed", type=int, default=42)
    args = ap.parse_args()

    # Each arterial approach has ONE through lane: capacity ~ 1800 * g/C = 660 veh/h.
    regimes = {
        "design": {"arterial_vph": 500.0, "cross_vph": 350.0},       # v/c ~ 0.76
        "oversaturated": {"arterial_vph": 1200.0, "cross_vph": 350.0},  # v/c ~ 1.8
    }
    scenarios = {label: _run_regime(args, label, **d) for label, d in regimes.items()}
    coord = CorridorCoordinator()
    net_text = (OUT_DIR / "corridor.net.xml").read_text(encoding="utf-8")
    green = _arterial_green_s(net_text)
    capacity = 1800.0 * green / coord.common_cycle_s
    for label, d in regimes.items():
        scenarios[label]["arterial_vph"] = d["arterial_vph"]
        scenarios[label]["through_lane_capacity_vph"] = capacity
        scenarios[label]["v_over_c"] = d["arterial_vph"] / capacity

    design = scenarios["design"]["comparisons"]
    result = {
        "experiment": "SUMO 3-junction arterial, paired seeds, Bernoulli arrivals",
        "common_cycle_s": coord.common_cycle_s,
        "arterial_green_s": green,
        "progression_speed_kmh": coord.config.progression_speed_kmh,
        "green_wave_offsets_s": coord.theoretical_offsets,
        "scenarios": scenarios,
        # Headline = coordinated direction (SB), design demand, vs simultaneous offsets.
        "headline": {
            "regime": "design",
            "direction": "SB",
            "baseline": "simultaneous",
            "travel_time_reduction_pct": design["green_wave_vs_simultaneous_SB"]["travel_time_s"]["pct_reduction"],
            "stops_reduction_pct": design["green_wave_vs_simultaneous_SB"]["stops_per_veh"]["pct_reduction"],
            "opposite_direction_travel_time_reduction_pct": design["green_wave_vs_simultaneous_NB"]["travel_time_s"]["pct_reduction"],
        },
    }
    RESULTS_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")

    summary = json.loads(SUMMARY_JSON.read_text(encoding="utf-8")) if SUMMARY_JSON.exists() else {}
    summary["corridor"] = {
        **{k: result[k] for k in ("experiment", "common_cycle_s", "arterial_green_s",
                                   "green_wave_offsets_s", "headline")},
        "scenarios": {k: {kk: vv for kk, vv in v.items() if kk != "per_seed"} for k, v in scenarios.items()},
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    for label, sc in scenarios.items():
        print(f"\n[{label}] arterial {sc['arterial_vph']:.0f} veh/h, v/c={sc['v_over_c']:.2f}")
        for key, comp in sc["comparisons"].items():
            for metric, r in comp.items():
                lo, hi = r["ci95_abs"]
                print(f"  {key:34s} {metric:14s} {r['baseline_mean']:7.2f} -> {r['treatment_mean']:7.2f} "
                      f"({r['pct_reduction']:+5.1f}%)  95% CI abs [{lo:.2f}, {hi:.2f}]")
    print(f"\nwrote {RESULTS_JSON} and updated {SUMMARY_JSON}")


def _run_regime(args: argparse.Namespace, label: str, arterial_vph: float, cross_vph: float) -> dict:

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    net, rou, _ = generate_corridor_network(output_dir=OUT_DIR, duration_s=args.duration)
    base_net = net.read_text(encoding="utf-8")
    rou_stoch = OUT_DIR / f"corridor_{label}.rou.xml"
    rou_stoch.write_text(
        _stochastic_routes(rou.read_text(encoding="utf-8"), arterial_vph, cross_vph), encoding="utf-8"
    )

    coord = CorridorCoordinator()
    cycle = coord.common_cycle_s
    green_wave = coord.theoretical_offsets
    junctions = list(green_wave)
    end_s = args.duration + 900.0  # let the network drain

    seeds = list(range(args.first_seed, args.first_seed + args.seeds))
    per_seed: dict[str, list[dict]] = {"simultaneous": [], "random": [], "green_wave": []}

    for seed in seeds:
        rng = random.Random(seed)
        plans = {
            "simultaneous": {j: 0.0 for j in junctions},
            "random": {j: (0.0 if i == 0 else rng.uniform(0.0, cycle)) for i, j in enumerate(junctions)},
            "green_wave": green_wave,
        }
        for name, offsets in plans.items():
            net_path = OUT_DIR / f"net_{name}.net.xml"
            net_path.write_text(_set_offsets(base_net, offsets), encoding="utf-8")
            trip = OUT_DIR / f"trip_{label}_{name}_{seed}.xml"
            _run(net_path, rou_stoch, seed, end_s, trip)
            m = _arterial_metrics(trip)
            per_seed[name].append({"seed": seed, "offsets": offsets, **m})
            print(f"[{label}] seed {seed} {name:12s} SB tt={m['SB']['travel_time_s']:.1f}s "
                  f"stops={m['SB']['stops_per_veh']:.2f} | NB tt={m['NB']['travel_time_s']:.1f}s")

    def series(plan: str, direction: str, key: str) -> list[float]:
        return [r[direction][key] for r in per_seed[plan]]

    comparisons: dict[str, dict] = {}
    for baseline in ("simultaneous", "random"):
        for direction in ("SB", "NB"):
            comparisons[f"green_wave_vs_{baseline}_{direction}"] = {
                key: _paired(series(baseline, direction, key), series("green_wave", direction, key))
                for key in ("travel_time_s", "stops_per_veh", "time_loss_s")
            }

    return {"seeds": seeds, "per_seed": per_seed, "comparisons": comparisons}


if __name__ == "__main__":
    main()
