"""Single source of truth for every number quoted in reports, slides and PDFs.

All values are read from reports/results_summary.json, which
scripts/consolidate_results.py builds from the experiment outputs. Document
generators must import from here instead of hardcoding figures, so a document
can never quote a number that no experiment produced.

Missing sections raise KeyError on purpose: a document should fail to build
rather than print an invented fallback.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from src import config

SUMMARY_PATH = config.ROOT / "reports" / "results_summary.json"


@lru_cache(maxsize=1)
def summary() -> dict:
    return json.loads(Path(SUMMARY_PATH).read_text(encoding="utf-8"))


def pct(x: float, digits: int = 1) -> str:
    """Signed percentage, e.g. '+38.1%' / '-24.6%'."""
    return f"{x:+.{digits}f}%"


# ---------------- detection / counting ----------------
def detection() -> dict:
    s = summary()
    fair = s["detection_fair"]
    return {
        "finetuned_map50_7cls": s["finetuned"]["map50"],
        "finetuned_map50_95_7cls": s["finetuned"]["map50_95"],
        "precision_7cls": s["finetuned"].get("precision"),
        "recall_7cls": s["finetuned"].get("recall"),
        "fair_classes": fair["classes"],
        "coco_map50_4cls": fair["coco_map50"],
        "finetuned_map50_4cls": fair["finetuned_map50"],
        "delta_map50_4cls": fair["delta_map50"],
        "coco_map50_95_4cls": fair["coco_map50_95"],
        "finetuned_map50_95_4cls": fair["finetuned_map50_95"],
        "per_class": s["finetuned"]["per_class"],
    }


def counting() -> dict:
    return dict(summary()["count"])


# ---------------- PCU experiment ----------------
def pcu() -> dict:
    """Calibration + naive vs literature-PCU vs calibrated-PCU plans in SUMO."""
    return summary()["pcu_sumo"]


def pcu_headline() -> dict:
    sc = pcu()["scenarios"]["mixed"]["delay_vs_naive"]
    return {
        "literature_vs_naive_pct": -sc["pcu_literature"]["pct_reduction"],   # + = more delay
        "literature_ci95_abs": sc["pcu_literature"]["ci95_abs"],
        "calibrated_vs_naive_pct": -sc["pcu_calibrated"]["pct_reduction"],
        "calibrated_ci95_abs": sc["pcu_calibrated"]["ci95_abs"],
        "effective_pcu": pcu()["calibration"]["effective_pcu"],
        "literature_pcu": pcu()["calibration"]["literature_pcu"],
        "saturation_flow_veh_h_lane": pcu()["calibration"]["saturation_flow_veh_h_lane"],
    }


# ---------------- corridor ----------------
def corridor() -> dict:
    return summary()["corridor"]


def corridor_headline() -> dict:
    c = corridor()
    design = c["scenarios"]["design"]["comparisons"]["green_wave_vs_simultaneous_SB"]
    over = c["scenarios"]["oversaturated"]["comparisons"]["green_wave_vs_simultaneous_SB"]
    return {
        "offsets_s": c["green_wave_offsets_s"],
        "cycle_s": c["common_cycle_s"],
        "travel_time_reduction_pct": design["travel_time_s"]["pct_reduction"],
        "travel_time_ci95_abs": design["travel_time_s"]["ci95_abs"],
        "stops_reduction_pct": design["stops_per_veh"]["pct_reduction"],
        "stops_ci95_abs": design["stops_per_veh"]["ci95_abs"],
        "opposite_direction_travel_time_reduction_pct": c["headline"]["opposite_direction_travel_time_reduction_pct"],
        "design_v_over_c": c["scenarios"]["design"]["v_over_c"],
        "oversaturated_travel_time_reduction_pct": over["travel_time_s"]["pct_reduction"],
        "oversaturated_v_over_c": c["scenarios"]["oversaturated"]["v_over_c"],
        "n_seeds": design["travel_time_s"]["n_seeds"],
    }


# ---------------- reinforcement learning ----------------
def rl_paired() -> dict:
    """{'normal'|'stress': {controller: {baseline_mean, controller_mean, pct_reduction, ci95_abs, n_seeds}}}.

    pct_reduction > 0 means LESS delay than Fixed-Time; < 0 means MORE delay.
    """
    return summary()["rl"]["paired_vs_fixed_time"]


def rl_sentence(controller: str, scenario: str) -> str:
    """Plain-language result, correct whichever way the sign goes."""
    r = rl_paired()[scenario][controller]
    lo, hi = r["ci95_abs"]
    if lo > 0:
        verdict = "lower delay than Fixed-Time"
    elif hi < 0:
        verdict = "higher delay than Fixed-Time"
    else:
        verdict = "no significant difference from Fixed-Time"
    return (f"{controller}, {scenario} demand: {r['baseline_mean']:.1f} -> {r['controller_mean']:.1f} s/veh "
            f"({-r['pct_reduction']:+.1f}% delay; 95% CI of reduction [{lo:.1f}, {hi:.1f}] s, "
            f"{r['n_seeds']} paired seeds): {verdict}.")


def rl_metric() -> str:
    return summary()["rl"]["delay_metric"]


# ---------------- design constants (from code, not experiments) ----------------
def clearance() -> dict:
    from src.decision import clearance as c
    return {"yellow_s": c.DEFAULT_YELLOW_S, "all_red_s": c.DEFAULT_ALL_RED_S,
            "left_yellow_s": c.LEFT_YELLOW_S, "left_all_red_s": c.LEFT_ALL_RED_S}
