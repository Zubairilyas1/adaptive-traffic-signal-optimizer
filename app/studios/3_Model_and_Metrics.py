"""Page 3 - Model & Metrics: detector accuracy, validation curves, and engineering bounds."""

from __future__ import annotations

try:
    import _bootstrap  # noqa: F401
except ImportError:
    from app import _bootstrap  # noqa: F401

import json
import pandas as pd
import streamlit as st

from app.components.cards import render_executive_kpi_card_row, show_disclaimer
from app.components.state import init_state
from app.components.theme import apply_theme, render_breadcrumb, render_header
from src import config

init_state()
apply_theme()

# Top Breadcrumb & Console Header (Image 1 style)
render_breadcrumb("ANALYTICS > DETECTOR BENCHMARKS")
render_header(
    title="Model Accuracy & Quantitative Metrics",
    subtitle="Validation metrics, detection accuracy (mAP@0.5), PCU ablation, and documented bounds",
    chips=[
        ("MODEL: YOLOV8N FINE-TUNED", "chip-green"),
        ("TEST mAP@0.5 (7 CLASSES)", "chip-blue"),
        ("TEST SPLIT: HELD-OUT", "chip-amber"),
    ],
)


def _load_metrics(tag: str) -> dict | None:
    path = config.FIGURES_DIR / f"metrics_{tag}.json"
    if not path.exists():
        path = config.FIGURES_DIR / f"{tag}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


fine = _load_metrics("finetuned")
coco = _load_metrics("coco_baseline")


def _fair_delta(fine: dict | None, coco: dict | None) -> tuple[float, float, float] | None:
    """Like-for-like: mean AP@0.5 over the classes BOTH models detect (same test split)."""
    if not fine or not coco:
        return None
    coco_ap = {r["name"]: r["ap50"] for r in coco.get("per_class", [])}
    shared = [r for r in fine["per_class"] if r["name"] in coco_ap]
    if not shared:
        return None
    f = sum(r["ap50"] for r in shared) / len(shared)
    c = sum(coco_ap[r["name"]] for r in shared) / len(shared)
    return c, f, len(shared)


fair = _fair_delta(fine, coco)

if fine:
    render_executive_kpi_card_row([
        {
            "header": "Test mAP@0.5 (7 classes)",
            "value": f"{fine['map50']:.3f}",
            "delta": (f"{fair[1] - fair[0]:+.3f} vs COCO on {fair[2]} shared classes" if fair
                      else "COCO baseline not evaluated"),
            "delta_positive": bool(fair and fair[1] >= fair[0]),
            "icon": None,
        },
        {
            "header": "mAP@[0.5:0.95]",
            "value": f"{fine['map50_95']:.3f}",
            "delta": "High IoU Rigor",
            "delta_positive": True,
            "icon": None,
        },
        {
            "header": "Vehicle Classes",
            "value": f"{len(fine['per_class'])} classes",
            "delta": (f"+{len(fine['per_class']) - fair[2]} classes COCO lacks" if fair else "7-class detector"),
            "delta_positive": True,
            "icon": None,
        },
        {
            "header": "Held-Out Test Split",
            "value": f"{(_load_metrics('count') or {}).get('images', 'n/a')} imgs",
            "delta": "Annotated Benchmark",
            "delta_positive": True,
            "icon": None,
        },
    ])

st.subheader("Detector Accuracy (YOLOv8n)")

if fine and coco:
    rows = [
        {
            "Model Variant": "COCO zero-shot baseline",
            "Classes": 4,
            "mAP@0.5": round(coco["map50"], 3),
            "mAP@0.5:0.95": round(coco["map50_95"], 3),
        },
        {
            "Model Variant": "Fine-tuned 7-class (ours)",
            "Classes": len(fine["per_class"]),
            "mAP@0.5": round(fine["map50"], 3),
            "mAP@0.5:0.95": round(fine["map50_95"], 3),
        },
    ]
    if fair:
        rows.insert(1, {
            "Model Variant": f"Fine-tuned, same {fair[2]} classes as COCO",
            "Classes": fair[2],
            "mAP@0.5": round(fair[1], 3),
            "mAP@0.5:0.95": None,
        })
    det_df = pd.DataFrame(rows)
    det_df["mAP@0.5:0.95"] = [f"{v:.3f}" if pd.notna(v) else "not evaluated" for v in det_df["mAP@0.5:0.95"]]
    st.dataframe(det_df, width="stretch", hide_index=True)
    if fair:
        st.success(
            f"On the {fair[2]} classes both models detect, fine-tuning improves mAP@0.5 by "
            f"{fair[1] - fair[0]:+.3f} ({fair[0]:.3f} -> {fair[1]:.3f}). It also adds "
            f"{len(fine['per_class']) - fair[2]} classes COCO cannot detect (autorickshaw, van, tractor). "
            "Comparing the 7-class mean with the 4-class COCO mean would not be like-for-like.",
        )
elif fine:
    st.dataframe(pd.DataFrame([{
        "Model Variant": "Fine-tuned 7-class (ours)",
        "mAP@0.5": round(fine["map50"], 3),
        "mAP@0.5:0.95": round(fine["map50_95"], 3),
    }]), width="stretch", hide_index=True)
else:
    st.warning("No metrics found. Run scripts/evaluate_detector.py first.")

if fine:
    st.markdown("**Per-Class Average Precision (Held-out Test Split)**")
    pc = pd.DataFrame(fine["per_class"]).rename(
        columns={"class_id": "id", "name": "Class", "ap50": "AP@0.5", "ap50_95": "AP@0.5:0.95"}
    )
    st.dataframe(pc.round(3), width="stretch", hide_index=True)

    # Interactive per-class comparison (hover for exact values)
    import altair as alt

    from app.components.charts import _apply_telemetry_theme

    # field names must not contain "." - Vega-Lite reads "AP@0.5" as nested access and drew no bars
    rows = [{"Class": r["name"], "Model": "Fine-tuned (ours)", "AP50": r["ap50"]} for r in fine["per_class"]]
    if coco:
        rows += [{"Class": r["name"], "Model": "COCO baseline", "AP50": r["ap50"]} for r in coco.get("per_class", [])]
    ap_chart = alt.Chart(pd.DataFrame(rows)).mark_bar().encode(
        x=alt.X("Class:N", sort=[r["name"] for r in fine["per_class"]], title=None),
        xOffset="Model:N",
        y=alt.Y("AP50:Q", scale=alt.Scale(domain=[0, 1]), title="AP@0.5"),
        color=alt.Color("Model:N", scale=alt.Scale(range=["#94a3b8", "#2563eb"])),
        tooltip=["Class", "Model", alt.Tooltip("AP50:Q", format=".3f", title="AP@0.5")],
    ).properties(height=280, title="AP@0.5 per class (COCO has no autorickshaw, van or tractor class)")
    st.altair_chart(_apply_telemetry_theme(ap_chart), width="stretch")

st.divider()

# Validation Tabs
tab_count, tab_ablation, tab_domain, tab_curves = st.tabs([
    "Count Accuracy",
    "PCU Weighting Ablation",
    "Domain Gap Evaluation",
    "Training Curves",
])

with tab_count:
    count = _load_metrics("count")
    if count:
        render_executive_kpi_card_row([
            {
                "header": "Mean Absolute Error",
                "value": f"{count['mae']:.2f}",
                "delta": "VEH / IMAGE",
                "delta_positive": count["mae"] < 2.0,
                "icon": None,
            },
            {
                "header": "Root Mean Squared Error",
                "value": f"{count['rmse']:.2f}",
                "delta": "STDEV SENSITIVE",
                "delta_positive": count["rmse"] < 3.0,
                "icon": None,
            },
            {
                "header": "Systematic Bias",
                "value": f"{count['bias']:+.2f}",
                "delta": "NEAR ZERO OFFSET",
                "delta_positive": abs(count["bias"]) < 0.5,
                "icon": None,
            },
            {
                "header": "Exact Match Rate",
                "value": f"{count['exact_match_pct']:.1f}%",
                "delta": "PERFECT MATCH",
                "delta_positive": True,
                "icon": None,
            },
        ])
        scatter = config.FIGURES_DIR / "count_accuracy.png"
        if scatter.exists():
            c_img, _ = st.columns([3, 1])
            with c_img:
                st.image(
                    str(scatter),
                    caption="Figure 3.1: Predicted vs. Ground-Truth Kinematic Vehicle Counts (R² & Residuals)",
                    width="stretch",
                )
    else:
        st.info("Run `python scripts/count_accuracy.py --device cpu` to generate counts evaluation.")

with tab_ablation:
    cal_path = config.REPORTS_DIR / "sumo_pcu_calibration.json"
    pcu_path = config.REPORTS_DIR / "pcu_sumo_results.json"
    if cal_path.exists() and pcu_path.exists():
        cal = json.loads(cal_path.read_text(encoding="utf-8"))
        pcu_res = json.loads(pcu_path.read_text(encoding="utf-8"))
        st.markdown("**Step 1: SUMO discharge calibration (effective PCU per class)**")
        st.dataframe(pd.DataFrame([
            {"Class": c, "Saturation headway (s)": round(h, 2),
             "Effective PCU (SUMO)": round(cal["effective_pcu"][c], 2),
             "Literature PCU (config)": cal["literature_pcu"][c]}
            for c, h in cal["saturation_headway_s"].items()
        ]), width="stretch", hide_index=True)
        st.markdown("**Step 2: the same traffic under each Webster plan (paired seeds)**")
        rows = []
        for scen, sc in pcu_res["scenarios"].items():
            base = next(iter(sc["delay_vs_naive"].values()))["naive_mean_s"]
            for name, plan in sc["plans"].items():
                d = sc["delay_vs_naive"].get(name)
                rows.append({
                    "Scenario": scen, "Plan": name,
                    "Greens P1/P2 (s)": f"{plan['green_s']['P1']:.1f} / {plan['green_s']['P2']:.1f}",
                    "Mean delay (s/veh)": round(d["treatment_mean_s"] if d else base, 1),
                    "Delay change vs naive": "-" if d is None else f"{-d['pct_reduction']:+.1f}%",
                    "95% CI of reduction (s)": "-" if d is None else
                        f"[{d['ci95_abs'][0]:.1f}, {d['ci95_abs'][1]:.1f}]",
                })
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        st.caption(
            f"{pcu_res['metric']}; {len(pcu_res['seeds'])} paired seeds. A CI that excludes 0 is significant. "
            "Literature PCU factors over-weight heavy vehicles relative to SUMO's vehicle models; "
            "PCU weighting helps only when the factors are calibrated to local discharge behaviour."
        )
    else:
        st.info("Run `python scripts/calibrate_sumo_pcu.py` then `python scripts/pcu_sumo_experiment.py`.")

with tab_domain:
    domain = _load_metrics("domain_gap")
    if domain:
        d = st.columns(3)
        d[0].metric("Images Sampled", domain["images_sampled"])
        d[1].metric("Mean Detections/Img", f"{domain['mean_detections_per_image']:.2f}")
        d[2].metric("Classes Found", len(domain["class_distribution"]))
        st.dataframe(pd.DataFrame([domain["class_distribution"]]), width="stretch", hide_index=True)
        dg = config.FIGURES_DIR / "domain_gap.png"
        if dg.exists():
            c_dg, _ = st.columns([3, 1])
            with c_dg:
                st.image(
                    str(dg),
                    caption="Figure 3.2: Fine-Tuned Detector Cross-Domain Generalization & Class Distribution",
                    width="stretch",
                )
    else:
        st.info("Run `python scripts/domain_gap.py --device cpu` to generate domain gap metrics.")

with tab_curves:
    fig_dir = config.REPORTS_DIR / "kaggle_training"
    fig_meta = [
        ("results.png", "Figure 3.3: YOLOv8 Training Losses & Convergence Metrics"),
        ("confusion_matrix.png", "Figure 3.4: Multi-Class Normalized Confusion Matrix"),
        ("BoxPR_curve.png", "Figure 3.5: Precision-Recall Curve Across Vehicle Classes"),
        ("BoxF1_curve.png", "Figure 3.6: F1-Score Confidence Trajectory Curve"),
    ]
    cols = st.columns(2)
    shown = 0
    for name, caption in fig_meta:
        p = fig_dir / name
        if p.exists():
            cols[shown % 2].image(str(p), caption=caption, width="stretch")
            shown += 1
    if shown == 0:
        st.info("Training curve figures not found in reports/kaggle_training/.")

show_disclaimer()
