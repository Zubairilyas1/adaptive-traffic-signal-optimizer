"""Consolidate all evaluation metrics into one summary (MD + JSON).

Reads whatever metrics exist under reports/figures/ and writes
reports/results_summary.md and .json for the report and slides.

Usage
-----
    .\\.venv\\Scripts\\python.exe scripts\\consolidate_results.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402


def load(tag: str) -> dict | None:
    path = config.FIGURES_DIR / f"{tag}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def main() -> int:
    figs = config.FIGURES_DIR
    fine = load("metrics_finetuned")
    coco = load("metrics_coco_baseline")
    count = load("metrics_count")
    ablation = load("ablation_pcu")
    synth = load("analysis_synthetic")

    lines: list[str] = ["# Results Summary", ""]
    summary: dict = {}

    lines.append("## Detection accuracy (test split)")
    lines.append("")
    lines.append("| Model | Classes | mAP@0.5 | mAP@0.5:0.95 |")
    lines.append("|---|---|---|---|")
    if coco:
        lines.append(f"| COCO zero-shot baseline | 4 | {coco['map50']:.3f} | {coco['map50_95']:.3f} |")
        summary["coco"] = coco
    if fine:
        lines.append(f"| Fine-tuned (ours) | {len(fine['per_class'])} | {fine['map50']:.3f} | {fine['map50_95']:.3f} |")
        summary["finetuned"] = fine
    lines.append("")
    if fine and coco:
        coco_ap = {r["name"]: r for r in coco["per_class"]}
        shared = [r for r in fine["per_class"] if r["name"] in coco_ap]
        if shared:
            f50 = sum(r["ap50"] for r in shared) / len(shared)
            c50 = sum(coco_ap[r["name"]]["ap50"] for r in shared) / len(shared)
            f95 = sum(r["ap50_95"] for r in shared) / len(shared)
            c95 = sum(coco_ap[r["name"]]["ap50_95"] for r in shared) / len(shared)
            summary["detection_fair"] = {
                "classes": [r["name"] for r in shared],
                "coco_map50": c50, "finetuned_map50": f50, "delta_map50": f50 - c50,
                "coco_map50_95": c95, "finetuned_map50_95": f95, "delta_map50_95": f95 - c95,
                "note": "Same test split, same 4 COCO-compatible classes for both models.",
            }
            lines.append("### Like-for-like comparison (4 shared classes)")
            lines.append("")
            lines.append("| Class | COCO AP@0.5 | Fine-tuned AP@0.5 | Gain |")
            lines.append("|---|---|---|---|")
            for r in shared:
                c = coco_ap[r["name"]]["ap50"]
                lines.append(f"| {r['name']} | {c:.3f} | {r['ap50']:.3f} | {r['ap50'] - c:+.3f} |")
            lines.append(f"| **mean (4 classes)** | **{c50:.3f}** | **{f50:.3f}** | **{f50 - c50:+.3f}** |")
            lines.append("")
            lines.append(f"mAP@0.5:0.95 on the same 4 classes: {c95:.3f} -> {f95:.3f} ({f95 - c95:+.3f}). "
                         "The headline 0.727 vs 0.944 compares 4 classes against 7; use this table for a fair delta.")
            lines.append("")

    if fine:
        lines.append("### Per-class AP (fine-tuned)")
        lines.append("")
        lines.append("| id | class | AP@0.5 | AP@0.5:0.95 |")
        lines.append("|---|---|---|---|")
        for row in fine["per_class"]:
            lines.append(f"| {row['class_id']} | {row['name']} | {row['ap50']:.3f} | {row['ap50_95']:.3f} |")
        lines.append("")

    if count:
        lines.append("## Count accuracy (counting is what the analysis layer uses)")
        lines.append("")
        lines.append(f"- Images: {count['images']}, ground-truth boxes: {count['gt_boxes']}, predicted: {count['pred_boxes']}")
        lines.append(f"- **MAE**: {count['mae']:.3f} vehicles/image")
        lines.append(f"- RMSE: {count['rmse']:.3f}")
        lines.append(f"- Bias: {count['bias']:+.3f}")
        lines.append(f"- Exact-count matches: {count['exact_match_pct']:.1f}%")
        if count.get("r2") is not None:
            lines.append(f"- **R² (agreement with 1:1 line)**: {count['r2']:.3f}  (Pearson r = {count['pearson_r']:.3f})")
        lines.append("")
        summary["count"] = count

    if ablation:
        lines.append("## Ablation - does PCU weighting matter?")
        lines.append("")
        lines.append(f"Window: {ablation['window_s']:.0f}s")
        lines.append("")
        lines.append("| Quantity | Naive count | PCU-weighted |")
        lines.append("|---|---|---|")
        lines.append(f"| flow P1 (PCU/h) | {ablation['naive']['flow_p1']:.0f} | {ablation['pcu']['flow_p1']:.0f} |")
        lines.append(f"| flow P2 (PCU/h) | {ablation['naive']['flow_p2']:.0f} | {ablation['pcu']['flow_p2']:.0f} |")
        lines.append(f"| cycle (s) | {ablation['naive']['cycle']:.1f} | {ablation['pcu']['cycle']:.1f} |")
        lines.append(f"| green P1 (s) | {ablation['naive']['green']['P1']:.1f} | {ablation['pcu']['green']['P1']:.1f} |")
        lines.append(f"| green P2 (s) | {ablation['naive']['green']['P2']:.1f} | {ablation['pcu']['green']['P2']:.1f} |")
        lines.append(f"| avg delay (s/veh) | {ablation['naive']['avg_delay']:.2f} | {ablation['pcu']['avg_delay']:.2f} |")
        lines.append("")
        lines.append(f"**Green-time difference on P1: {ablation['green_p1_difference_s']:.1f} s** - PCU weighting changes the recommended plan.")
        lines.append("")
        lines.append("Note: the delays above are Webster's analytical estimate, each computed on that plan's own "
                     "assumed flows, so they are not comparable with each other. The SUMO experiment below "
                     "measures both plans on the same traffic.")
        lines.append("")
        summary["ablation"] = ablation

    cal_path = config.REPORTS_DIR / "sumo_pcu_calibration.json"
    pcu_path = config.REPORTS_DIR / "pcu_sumo_results.json"
    if cal_path.exists() and pcu_path.exists():
        cal = json.loads(cal_path.read_text(encoding="utf-8"))
        pcu = json.loads(pcu_path.read_text(encoding="utf-8"))
        lines.append("## PCU weighting tested in SUMO (same traffic, paired seeds)")
        lines.append("")
        lines.append(f"Calibration ({cal['method']}):")
        lines.append("")
        lines.append("| Class | Saturation headway (s) | Effective PCU in SUMO | Literature PCU |")
        lines.append("|---|---|---|---|")
        for c, h in cal["saturation_headway_s"].items():
            lines.append(f"| {c} | {h:.2f} | {cal['effective_pcu'][c]:.2f} | {cal['literature_pcu'][c]:.1f} |")
        lines.append("")
        lines.append(f"Measured saturation flow: {cal['saturation_flow_veh_h_lane']:.0f} veh/h/lane.")
        lines.append("")
        lines.append("| Scenario | Plan | Cycle (s) | Greens P1/P2 (s) | Mean delay (s/veh) | vs naive | 95% CI of reduction (s) |")
        lines.append("|---|---|---|---|---|---|---|")
        for scen, sc in pcu["scenarios"].items():
            for name, plan in sc["plans"].items():
                g = plan["green_s"]
                if name == "naive":
                    first = next(iter(sc["delay_vs_naive"].values()))
                    lines.append(f"| {scen} | {name} | {plan['cycle_s']:.0f} | {g['P1']:.1f}/{g['P2']:.1f} | "
                                 f"{first['naive_mean_s']:.1f} | - | - |")
                else:
                    d = sc["delay_vs_naive"][name]
                    lo, hi = d["ci95_abs"]
                    lines.append(f"| {scen} | {name} | {plan['cycle_s']:.0f} | {g['P1']:.1f}/{g['P2']:.1f} | "
                                 f"{d['treatment_mean_s']:.1f} | {d['pct_reduction']:+.1f}% | [{lo:.1f}, {hi:.1f}] |")
        lines.append("")
        lines.append("Literature PCU factors over-weight heavy vehicles relative to SUMO's vehicle models and "
                     "increase delay; factors calibrated from measured discharge headways do not. PCU weighting "
                     "is only beneficial when the factors match local discharge behaviour.")
        lines.append("")
        summary["pcu_sumo"] = {
            "calibration": {k: cal[k] for k in ("method", "saturation_headway_s", "effective_pcu",
                                                 "literature_pcu", "saturation_flow_veh_h_lane")},
            "experiment": pcu["experiment"],
            "metric": pcu["metric"],
            "seeds": pcu["seeds"],
            "scenarios": {s: {"plans": v["plans"], "delay_vs_naive": v["delay_vs_naive"],
                              "demand_veh_h": v["demand_veh_h"]} for s, v in pcu["scenarios"].items()},
        }

    if synth:
        lines.append("## Signal optimization (synthetic 2-phase demo)")
        lines.append("")
        lines.append(f"- Critical flow ratio Y: {synth['plan']['Y']:.3f}")
        lines.append(f"- Optimized cycle: {synth['plan']['cycle']:.1f} s")
        lines.append(f"- Fixed-time avg delay: {synth['delay']['fixed_avg_s']:.2f} s/veh")
        lines.append(f"- Webster avg delay: {synth['delay']['optimized_avg_s']:.2f} s/veh")
        lines.append(f"- **Delay reduction: {synth['delay']['reduction_pct']:.1f}%**")
        lines.append("")
        summary["synthetic"] = synth

    domain = load("metrics_domain_gap")
    if domain:
        lines.append("## Domain gap (external clip)")
        lines.append("")
        lines.append(f"- External clip: {domain.get('clip', 'n/a')}")
        lines.append(f"- Detection quality vs benchmark: {domain.get('note', '')}")
        lines.append("")
        summary["domain_gap"] = domain

    rl = load("rl_comparison")
    if rl:
        lines.append("## Adaptive control: Fixed-Time vs Rule-Based vs PPO (SUMO)")
        lines.append("")
        for scenario in ("normal", "stress"):
            rows = rl.get(scenario, [])
            if not rows:
                continue
            lines.append(f"**{scenario.capitalize()} demand**")
            lines.append("")
            if "mean_delay_s" in rows[0]:
                lines.append("| Controller | Avg queue | Mean delay (s/veh) | Finished | Unfinished |")
                lines.append("|---|---|---|---|---|")
                for r in rows:
                    lines.append(f"| {r['controller']} | {r['avg_queue']:.2f} | {r['mean_delay_s']:.1f} | "
                                 f"{r['finished']:.0f} | {r['unfinished']:.0f} |")
            else:
                lines.append("| Controller | Avg queue | Avg delay (s/veh) | Throughput |")
                lines.append("|---|---|---|---|")
                for r in rows:
                    lines.append(f"| {r['controller']} | {r['avg_queue']:.2f} | {r['avg_delay']:.2f} | {r['throughput']} |")
            lines.append("")
        for scen, comp in (rl.get("paired_vs_fixed_time") or {}).items():
            for ctrl, c in comp.items():
                lo, hi = c["ci95_abs"]
                lines.append(f"- {scen}: {ctrl} vs Fixed-Time delay {c['baseline_mean']:.1f} -> "
                             f"{c['controller_mean']:.1f} s/veh ({c['pct_reduction']:+.1f}% reduction; "
                             f"95% CI of reduction [{lo:.1f}, {hi:.1f}] s, {c['n_seeds']} paired seeds)")
        if rl.get("delay_metric"):
            lines.append("")
            lines.append(f"Delay metric: {rl['delay_metric']}.")
        lines.append("")
        summary["rl"] = rl

    corridor_path = config.REPORTS_DIR / "corridor_results.json"
    if corridor_path.exists():
        corridor = json.loads(corridor_path.read_text(encoding="utf-8"))
        lines.append("## Arterial green-wave coordination (SUMO, measured)")
        lines.append("")
        lines.append(f"{corridor['experiment']}. Common cycle {corridor['common_cycle_s']:.0f} s, "
                     f"arterial green {corridor['arterial_green_s']:.0f} s, offsets {corridor['green_wave_offsets_s']}.")
        lines.append("")
        for regime, sc in corridor["scenarios"].items():
            lines.append(f"**{regime}** (arterial {sc['arterial_vph']:.0f} veh/h, v/c = {sc['v_over_c']:.2f}, "
                         f"{len(sc['seeds'])} seeds)")
            lines.append("")
            lines.append("| Comparison | Metric | Baseline | Green wave | Reduction | 95% CI (abs) |")
            lines.append("|---|---|---|---|---|---|")
            for key, metrics in sc["comparisons"].items():
                for metric, r in metrics.items():
                    lo, hi = r["ci95_abs"]
                    lines.append(f"| {key.replace('green_wave_vs_', '')} | {metric} | {r['baseline_mean']:.2f} | "
                                 f"{r['treatment_mean']:.2f} | {r['pct_reduction']:+.1f}% | [{lo:.2f}, {hi:.2f}] |")
            lines.append("")
        summary["corridor"] = {
            **{k: corridor[k] for k in ("experiment", "common_cycle_s", "arterial_green_s",
                                         "green_wave_offsets_s", "headline")},
            "scenarios": {k: {kk: vv for kk, vv in v.items() if kk != "per_seed"}
                          for k, v in corridor["scenarios"].items()},
        }

    report = config.REPORTS_DIR / "results_summary.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    json_out = config.REPORTS_DIR / "results_summary.json"
    json_out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nwritten -> {report}")
    print(f"written -> {json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
