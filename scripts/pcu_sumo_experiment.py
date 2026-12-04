"""Does PCU weighting improve the signal plan? Measured in SUMO.

The old ablation (scripts/ablation_pcu.py) scored each plan with Webster's
delay formula on that plan's *own* assumed flows, so the two delays were not
comparable. Here both plans run on the SAME mixed traffic in SUMO:

  naive          : Webster cycle/greens from raw vehicle counts (every vehicle = 1)
  pcu_literature : PCU-weighted counts with config.PCU_FACTORS (literature values)
  pcu_calibrated : PCU factors and saturation flow measured in SUMO by
                   scripts/calibrate_sumo_pcu.py (run that first)

Vehicle physics come from SUMO's built-in vehicle-class models (a bus is 12 m
long and accelerates slowly, a motorcycle is 2.2 m), so heavy vehicles really
do take longer to discharge. Neither plan is told how SUMO behaves.

Scenarios
---------
* mixed       : N-S approaches carry many buses/trucks, E-W mostly two-wheelers,
                with similar vehicle counts -> naive and PCU plans disagree.
* mixed_high  : the same composition at 1.6x the volume.
* homogeneous : cars only (control) -> both plans must be identical.

Metric: mean per-vehicle delay = timeLoss + departDelay from SUMO tripinfo over
all generated vehicles incl. unfinished, 10 paired seeds, 95% Student-t CI.

Usage
-----
    .\\.venv\\Scripts\\python.exe scripts\\pcu_sumo_experiment.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402
from src.decision.webster import webster_cycle, webster_greens  # noqa: E402
from src.rl.evaluate import trip_delay_metrics  # noqa: E402
from src.sumo.network import APPROACHES, _sumo_bin, build_intersection  # noqa: E402

OUT_DIR = config.ROOT / "runs" / "pcu_experiment"
DURATION_S = 1800
SEEDS = list(range(42, 52))
LANES_PER_APPROACH = 2
YELLOW_S = 3
ALL_RED_S = 1  # yellow + all-red = config.LOST_TIME_PER_PHASE (4 s)

# SUMO vehicle types. Built-in vClass defaults; autorickshaw has no SUMO class,
# so it is a short, slow, weakly-accelerating passenger vehicle.
VTYPES = {
    "car": 'vClass="passenger"',
    "motorcycle": 'vClass="motorcycle"',
    "autorickshaw": 'vClass="passenger" length="3.0" maxSpeed="11.1" accel="1.5" guiShape="passenger/hatchback"',
    "bus": 'vClass="bus"',
    "truck": 'vClass="truck"',
}

# veh/h per approach and class
SCENARIOS = {
    "mixed": {
        "N": {"car": 280, "bus": 60, "truck": 60},
        "S": {"car": 260, "bus": 50, "truck": 50},
        "E": {"car": 150, "motorcycle": 330, "autorickshaw": 60},
        "W": {"car": 140, "motorcycle": 300, "autorickshaw": 50},
    },
    "mixed_high": {
        "N": {"car": 448, "bus": 96, "truck": 96},
        "S": {"car": 416, "bus": 80, "truck": 80},
        "E": {"car": 240, "motorcycle": 528, "autorickshaw": 96},
        "W": {"car": 224, "motorcycle": 480, "autorickshaw": 80},
    },
    "homogeneous": {
        "N": {"car": 520}, "S": {"car": 480}, "E": {"car": 420}, "W": {"car": 380},
    },
}
PHASES = {"P1": ("N", "S"), "P2": ("E", "W")}


CALIBRATION = config.ROOT / "reports" / "sumo_pcu_calibration.json"


def plan_for(scenario: dict, pcu: dict[str, float] | None, sat_per_lane: float = config.SATURATION_FLOW) -> dict:
    """Webster plan from per-approach flows; pcu=None counts every vehicle as 1."""
    def load(approach: str) -> float:
        return sum(v * (pcu.get(c, 1.0) if pcu else 1.0) for c, v in scenario[approach].items())

    sat = sat_per_lane * LANES_PER_APPROACH
    y = {p: max(load(a) for a in apps) / sat for p, apps in PHASES.items()}
    lost = config.LOST_TIME_PER_PHASE * len(PHASES)
    cycle, over = webster_cycle(sum(y.values()), lost)
    greens = webster_greens(y, cycle, lost)
    return {"flow_ratio": y, "Y": sum(y.values()), "cycle_s": cycle,
            "green_s": greens, "oversaturated": over}


def _routes(scenario: dict) -> str:
    rows = [f'    <vType id="{c}" {attrs}/>' for c, attrs in VTYPES.items()]
    for a, classes in scenario.items():
        inc, outs = APPROACHES[a]
        for c, vph in classes.items():
            for i, out in enumerate(outs):
                p = min(1.0, vph / 2.0 / 3600.0)
                rows.append(
                    f'    <flow id="{a}_{c}_{i}" type="{c}" begin="0" end="{DURATION_S}" '
                    f'probability="{p:.5f}" from="{inc}" to="{out}" departLane="best" departSpeed="max"/>'
                )
    return '<?xml version="1.0" encoding="UTF-8"?>\n<routes>\n' + "\n".join(rows) + "\n</routes>\n"


def _ns_links(net: Path) -> list[bool]:
    """linkIndex -> True if the link comes from a N/S approach."""
    links: dict[int, bool] = {}
    for c in ET.parse(str(net)).getroot().iter("connection"):
        if c.get("tl") == "C":
            links[int(c.get("linkIndex"))] = c.get("from", "")[:1] in ("N", "S")
    return [links[i] for i in sorted(links)]


def _tls(plan: dict, ns: list[bool]) -> str:
    def state(ns_char: str, ew_char: str) -> str:
        return "".join(ns_char if x else ew_char for x in ns)

    g1 = round(plan["green_s"]["P1"])
    g2 = round(plan["green_s"]["P2"])
    phases = [
        (g1, state("G", "r")), (YELLOW_S, state("y", "r")), (ALL_RED_S, state("r", "r")),
        (g2, state("r", "G")), (YELLOW_S, state("r", "y")), (ALL_RED_S, state("r", "r")),
    ]
    body = "\n".join(f'        <phase duration="{d}" state="{s}"/>' for d, s in phases)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<additional>\n'
            f'    <tlLogic id="C" type="static" programID="plan" offset="0">\n{body}\n'
            "    </tlLogic>\n</additional>\n")


def _run(job: tuple[str, str, int]) -> dict:
    scen, plan_name, seed = job
    d = OUT_DIR / scen
    trip = d / f"trip_{plan_name}_{seed}.xml"
    cmd = [_sumo_bin("sumo.exe"), "-c", str(d / "intersection.sumocfg"),
           "--route-files", str(d / "mixed.rou.xml"),
           "--additional-files", str(d / f"tls_{plan_name}.add.xml"),
           "--seed", str(seed), "--no-step-log", "true", "--no-warnings", "true",
           "--time-to-teleport", "-1", "--end", str(DURATION_S + 600),
           "--tripinfo-output", str(trip), "--tripinfo-output.write-unfinished", "true"]
    subprocess.run(cmd, check=True, capture_output=True)
    m = trip_delay_metrics(trip)
    trip.unlink()
    return {"scenario": scen, "plan": plan_name, "seed": seed, **m}


def _paired(base: list[float], treat: list[float]) -> dict:
    b, t = np.asarray(base), np.asarray(treat)
    diff = b - t
    n = len(diff)
    sd = diff.std(ddof=1)
    half = float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n)) if sd > 0 else 0.0
    return {"naive_mean_s": float(b.mean()), "treatment_mean_s": float(t.mean()),
            "abs_reduction_s": float(diff.mean()),
            "ci95_abs": [float(diff.mean() - half), float(diff.mean() + half)],
            "pct_reduction": float(100 * diff.mean() / b.mean()), "n_seeds": n}


PLAN_NAMES = ("naive", "pcu_literature", "pcu_calibrated")


def main() -> int:
    if not CALIBRATION.exists():
        print("run scripts/calibrate_sumo_pcu.py first")
        return 1
    cal = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    jobs, plans = [], {}
    for scen, demand in SCENARIOS.items():
        d = OUT_DIR / scen
        build_intersection(duration=DURATION_S, out_dir=d)
        (d / "mixed.rou.xml").write_text(_routes(demand), encoding="utf-8")
        ns = _ns_links(d / "intersection.net.xml")
        plans[scen] = {
            "naive": plan_for(demand, None),
            "pcu_literature": plan_for(demand, config.PCU_FACTORS),
            "pcu_calibrated": plan_for(demand, cal["effective_pcu"], cal["saturation_flow_veh_h_lane"]),
        }
        for name, plan in plans[scen].items():
            (d / f"tls_{name}.add.xml").write_text(_tls(plan, ns), encoding="utf-8")
            jobs += [(scen, name, s) for s in SEEDS]

    with ProcessPoolExecutor(max_workers=6) as pool:
        runs = list(pool.map(_run, jobs))

    results = {}
    for scen in SCENARIOS:
        per = {p: sorted((r for r in runs if r["scenario"] == scen and r["plan"] == p), key=lambda r: r["seed"])
               for p in PLAN_NAMES}
        naive = [r["mean_delay_s"] for r in per["naive"]]
        results[scen] = {
            "demand_veh_h": SCENARIOS[scen],
            "plans": plans[scen],
            "delay_vs_naive": {p: _paired(naive, [r["mean_delay_s"] for r in per[p]]) for p in PLAN_NAMES[1:]},
            "unfinished_mean": {p: float(np.mean([r["unfinished"] for r in per[p]])) for p in per},
            "generated_mean": {p: float(np.mean([r["generated"] for r in per[p]])) for p in per},
        }
        for p in PLAN_NAMES:
            pl = plans[scen][p]
            line = (f"{scen:12s} {p:15s} C={pl['cycle_s']:5.1f}s g={pl['green_s']['P1']:4.1f}/"
                    f"{pl['green_s']['P2']:4.1f}  delay {np.mean([r['mean_delay_s'] for r in per[p]]):6.1f} s/veh")
            if p != "naive":
                dl = results[scen]["delay_vs_naive"][p]
                line += (f"  vs naive {dl['pct_reduction']:+6.1f}%  95% CI of reduction "
                         f"[{dl['ci95_abs'][0]:.1f}, {dl['ci95_abs'][1]:.1f}] s")
            print(line)

    payload = {
        "experiment": "SUMO 4-approach intersection, naive vs PCU-weighted Webster plan, paired seeds",
        "metric": "SUMO tripinfo timeLoss + departDelay, all generated vehicles incl. unfinished",
        "pcu_factors_literature": {c: config.PCU_FACTORS.get(c, 1.0) for c in VTYPES},
        "pcu_factors_calibrated": cal["effective_pcu"],
        "saturation_flow_literature_pcu_h_lane": config.SATURATION_FLOW,
        "saturation_flow_calibrated_veh_h_lane": cal["saturation_flow_veh_h_lane"],
        "duration_s": DURATION_S, "seeds": SEEDS, "scenarios": results,
    }
    out = config.ROOT / "reports" / "pcu_sumo_results.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
