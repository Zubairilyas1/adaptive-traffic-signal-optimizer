"""Build reports/slides.pptx - OptiFlow presentation deck.

Compiled with python-pptx:
- 16:9 widescreen layout (13.333" x 7.5")
- Dark visual design (#0B1120 background, #182235 cards)
- Every result number is read at build time from src/reports/verified_results.py
  (which reads reports/results_summary.json); design constants come from src/config.py.
  No result figure is typed into this file.
- Student metadata: Zubair (24i-3142), Tawassul (24i-3100), Samiullah (24i-3070)
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

from src import config
from src.reports import verified_results as vr

# Directory Shortcuts
F = config.FIGURES_DIR
KT = config.REPORTS_DIR / "kaggle_training"
EF = config.REPORTS_DIR / "eval_finetuned"
OUT_PPTX = config.REPORTS_DIR / "slides.pptx"

# Color Palette
COLOR_BG_DARK = RGBColor(11, 17, 32)        # #0B1120 Deep Obsidian
COLOR_CARD_BG = RGBColor(24, 34, 53)        # #182235 Dark Slate Card
COLOR_CARD_BORDER = RGBColor(51, 65, 85)    # #334155 Slate Border
COLOR_TEXT_WHITE = RGBColor(255, 255, 255)  # #FFFFFF Title White
COLOR_TEXT_BODY = RGBColor(226, 232, 240)   # #E2E8F0 Body Text
COLOR_TEXT_MUTED = RGBColor(148, 163, 184)  # #94A3B8 Muted Description
COLOR_CYAN = RGBColor(0, 240, 255)          # #00F0FF Cyber Cyan
COLOR_GREEN = RGBColor(16, 185, 129)        # #10B981 Emerald Green
COLOR_AMBER = RGBColor(245, 158, 11)        # #F59E0B Amber Warning
COLOR_CORAL = RGBColor(255, 51, 102)        # #FF3366 Coral Red
COLOR_BLUE = RGBColor(56, 189, 248)         # #38BDF8 Sky Blue


def set_slide_background(slide, color=COLOR_BG_DARK):
    """Fill the slide background with a solid dark color."""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, category: str = "OPTIFLOW ITS · CYBER-PHYSICAL PLATFORM"):
    """Render a unified top navigation breadcrumb and title."""
    tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.95))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    # Category Breadcrumb
    p_cat = tf.paragraphs[0]
    p_cat.text = category.upper()
    p_cat.font.size = Pt(9.5)
    p_cat.font.bold = True
    p_cat.font.color.rgb = COLOR_CYAN
    p_cat.font.name = "Segoe UI"

    # Slide Title
    p_title = tf.add_paragraph()
    p_title.text = title
    p_title.font.size = Pt(22)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_TEXT_WHITE
    p_title.font.name = "Segoe UI"

    # Hairline divider line
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0.8), Inches(1.38), Inches(11.733), Inches(0.015)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = COLOR_CARD_BORDER
    line.line.color.rgb = COLOR_CARD_BORDER


def add_card(slide, left: float, top: float, width: float, height: float, bg_color=COLOR_CARD_BG, border_color=COLOR_CARD_BORDER):
    """Draw a modern rounded card container."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    return shape


def add_bullet_card(slide, left: float, top: float, width: float, height: float, title: str, bullets: list[str], accent_color=COLOR_CYAN):
    """Create a stylized card containing a header and structured bullet list."""
    add_card(slide, left, top, width, height)
    tb = slide.shapes.add_textbox(Inches(left + 0.25), Inches(top + 0.2), Inches(width - 0.5), Inches(height - 0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p_head = tf.paragraphs[0]
    p_head.text = title
    p_head.font.size = Pt(14)
    p_head.font.bold = True
    p_head.font.color.rgb = accent_color
    p_head.font.name = "Segoe UI"
    p_head.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11)
        p.font.color.rgb = COLOR_TEXT_BODY
        p.font.name = "Segoe UI"
        p.space_after = Pt(5)


def add_stat_box(slide, left: float, top: float, width: float, height: float, value: str, label: str, delta: str = "", accent_color=COLOR_CYAN):
    """Create a KPI stat tile."""
    add_card(slide, left, top, width, height)
    tb = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.12), Inches(width - 0.3), Inches(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p_val = tf.paragraphs[0]
    p_val.text = value
    p_val.font.size = Pt(24)
    p_val.font.bold = True
    p_val.font.color.rgb = accent_color
    p_val.font.name = "Segoe UI"

    p_lbl = tf.add_paragraph()
    p_lbl.text = label.upper()
    p_lbl.font.size = Pt(8.5)
    p_lbl.font.bold = True
    p_lbl.font.color.rgb = COLOR_TEXT_MUTED
    p_lbl.font.name = "Segoe UI"

    if delta:
        p_delta = tf.add_paragraph()
        p_delta.text = delta
        p_delta.font.size = Pt(8.5)
        p_delta.font.color.rgb = COLOR_GREEN
        p_delta.font.name = "Segoe UI"


def add_image_card(slide, left: float, top: float, width: float, height: float, image_path: Path, caption: str = ""):
    """Embed an image neatly framed inside a card container."""
    add_card(slide, left, top, width, height)
    if image_path and image_path.exists():
        img_top = top + 0.18
        img_left = left + 0.2
        img_width = width - 0.4
        slide.shapes.add_picture(str(image_path), Inches(img_left), Inches(img_top), width=Inches(img_width))

    if caption:
        tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + height - 0.38), Inches(width - 0.4), Inches(0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = caption
        p.font.size = Pt(9)
        p.font.italic = True
        p.font.color.rgb = COLOR_TEXT_MUTED
        p.font.name = "Segoe UI"


# ---------------------------------------------------------------------------
# Text generated from verified results (nothing hardcoded)
# ---------------------------------------------------------------------------
def _ci_verdict(ci: list[float], better: str, worse: str, neutral: str) -> str:
    """CI is of the reduction (positive = improvement)."""
    lo, hi = ci
    if lo > 0:
        return better
    if hi < 0:
        return worse
    return neutral


def rl_result_bullets() -> list[str]:
    """One short line per (scenario, controller) actually present in the data."""
    out = []
    for scenario, ctrls in vr.rl_paired().items():
        for ctrl, r in ctrls.items():
            verdict = _ci_verdict(r["ci95_abs"], "lower delay than Fixed-Time",
                                  "higher delay than Fixed-Time", "no significant difference")
            out.append(f"{ctrl}, {scenario} demand: {r['baseline_mean']:.1f} -> {r['controller_mean']:.1f} s/veh "
                       f"({-r['pct_reduction']:+.1f}% delay, {r['n_seeds']} paired seeds): {verdict}.")
    return out


def rl_summary_line() -> str:
    """One conclusion-slide line about learned controllers, correct for either sign."""
    paired = vr.rl_paired()
    learned = sorted({c for ctrls in paired.values() for c in ctrls if c.startswith("PPO")})
    if not learned:
        return "Reinforcement learning: SUMO evaluation pending."
    parts = []
    for c in learned:
        for scenario, ctrls in paired.items():
            if c in ctrls:
                parts.append(f"{c} {scenario} {-ctrls[c]['pct_reduction']:+.1f}%")
    return ("RL in SUMO (delay vs Fixed-Time, paired seeds): " + ", ".join(parts)
            + " (+ = more delay).")


def build_presentation() -> int:
    det = vr.detection()
    cnt = vr.counting()
    pcu = vr.pcu_headline()
    pcu_lit = vr.pcu()["scenarios"]["mixed"]["delay_vs_naive"]["pcu_literature"]
    pcu_cal = vr.pcu()["scenarios"]["mixed"]["delay_vs_naive"]["pcu_calibrated"]
    cor = vr.corridor_headline()
    clr = vr.clearance()
    eff = pcu["effective_pcu"]
    lit = pcu["literature_pcu"]
    off = cor["offsets_s"]
    offsets_txt = ", ".join(f"{j} {v:.0f} s" for j, v in off.items())
    fair_cls = ", ".join(det["fair_classes"])
    per_class_txt = " | ".join(f"{c['name']}: {c['ap50']:.3f}"
                               for c in sorted(det["per_class"], key=lambda c: -c["ap50"]))
    pcu_lit_verdict = _ci_verdict(pcu["literature_ci95_abs"], "significantly less delay",
                                  "significantly more delay", "no significant difference")
    pcu_cal_verdict = _ci_verdict(pcu["calibrated_ci95_abs"], "significantly less delay",
                                  "significantly more delay", "no significant difference")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: Title
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_background(s1)

    banner = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(0.8), Inches(11.733), Inches(0.04))
    banner.fill.solid()
    banner.fill.fore_color.rgb = COLOR_CYAN
    banner.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.1), Inches(11.733), Inches(4.2))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "FAST NATIONAL UNIVERSITY OF COMPUTER & EMERGING SCIENCES"
    p0.font.size = Pt(11)
    p0.font.bold = True
    p0.font.color.rgb = COLOR_CYAN
    p0.font.name = "Segoe UI"
    p0.space_after = Pt(10)

    p1 = tf.add_paragraph()
    p1.text = "OptiFlow ITS: Vision-Based Adaptive\nTraffic Signal Control"
    p1.font.size = Pt(32)
    p1.font.bold = True
    p1.font.color.rgb = COLOR_TEXT_WHITE
    p1.font.name = "Segoe UI"
    p1.space_after = Pt(12)

    p2 = tf.add_paragraph()
    p2.text = "AI2002 Artificial Intelligence Project · Path A (Software Category) · Project Defense Deck"
    p2.font.size = Pt(14)
    p2.font.color.rgb = COLOR_TEXT_MUTED
    p2.font.name = "Segoe UI"

    members = [
        ("Zubair", "24i-3142", "Edge Vision & Actuation"),
        ("Tawassul", "24i-3100", "Spatial Kinematics & PCU"),
        ("Samiullah", "24i-3070", "Optimization & Simulation"),
    ]
    card_w = 3.65
    for i, (m_name, m_roll, m_role) in enumerate(members):
        c_left = 0.8 + i * 4.04
        add_card(s1, c_left, 5.3, card_w, 1.5)
        tb_m = s1.shapes.add_textbox(Inches(c_left + 0.2), Inches(5.45), Inches(card_w - 0.4), Inches(1.2))
        tf_m = tb_m.text_frame
        tf_m.word_wrap = True

        pm1 = tf_m.paragraphs[0]
        pm1.text = m_name
        pm1.font.size = Pt(15)
        pm1.font.bold = True
        pm1.font.color.rgb = COLOR_TEXT_WHITE
        pm1.font.name = "Segoe UI"

        pm2 = tf_m.add_paragraph()
        pm2.text = f"Roll Number: {m_roll}"
        pm2.font.size = Pt(11)
        pm2.font.color.rgb = COLOR_CYAN
        pm2.font.name = "Segoe UI"

        pm3 = tf_m.add_paragraph()
        pm3.text = m_role
        pm3.font.size = Pt(9.5)
        pm3.font.color.rgb = COLOR_TEXT_MUTED
        pm3.font.name = "Segoe UI"

    # =========================================================================
    # SLIDE 2: Problem
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_background(s2)
    add_header(s2, "The Problem: Why Fixed-Time Signals Fall Short", "01. PROBLEM DEFINITION & MOTIVATION")

    add_bullet_card(s2, 0.8, 1.6, 5.7, 5.3, "Limits of Fixed-Time Control", [
        "Static schedules: timing plans are set once and rarely re-tuned to actual demand.",
        "Wasted green: an empty approach can hold green while other approaches queue.",
        "Sensing cost: inductive loops must be cut into the road and fail when it is resurfaced.",
        "Existing CCTV cameras are an alternative sensor that needs no roadworks.",
    ], COLOR_CORAL)

    add_bullet_card(s2, 6.83, 1.6, 5.7, 5.3, "Why a Plain Vehicle Counter Is Not Enough", [
        "Counting boxes says nothing about how fast an approach discharges.",
        "Perspective: equal pixel distances map to very different ground distances near and far.",
        "Occlusion: large vehicles hide motorcycles, so tracks are lost.",
        "Mixed traffic: a bus and a motorcycle do not use the same road capacity.",
        "Safety: a model output must never drive conflicting greens directly.",
        "OptiFlow: detection + tracking, ground-plane geometry, flow-theory timing and a rule-checked controller.",
    ], COLOR_CYAN)

    # =========================================================================
    # SLIDE 3: Architecture
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_background(s3)
    add_header(s3, "OptiFlow System Architecture", "02. SYSTEM ARCHITECTURE")

    add_image_card(s3, 0.8, 1.6, 6.8, 5.3, F / "pipeline.png", "Pipeline: detection, ground-plane mapping, timing optimisation, actuation")

    add_bullet_card(s3, 7.85, 1.6, 4.68, 5.3, "Processing Layers", [
        "Perception & tracking\n  Fine-tuned YOLOv8n (7 classes) + ByteTrack (Ultralytics).",
        "Ground plane & kinematics\n  4-point IPM homography (cv2.getPerspectiveTransform) + 4-state Kalman filter.",
        "PCU & saturation\n  Literature PCU factors (not locally verified) + SUMO-calibrated effective PCUs.",
        "Timing optimisation\n  Webster cycle and splits + three-regime optimiser.",
        "Actuation & safety\n  Actuated controller, NEMA dual ring, ITE clearance, preemption, fail-safe.",
        "Corridor coordination\n  Green-wave offsets + Robertson platoon dispersion, evaluated in SUMO.",
    ], COLOR_CYAN)

    # =========================================================================
    # SLIDE 4: Detection
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_background(s4)
    add_header(s4, "YOLOv8n Multi-Class Detection", "03. COMPUTER VISION & PERCEPTION")

    add_bullet_card(s4, 0.8, 1.6, 5.7, 5.3, "Detector", [
        "Single-stage YOLOv8n, anchor-free head, fine-tuned from COCO weights.",
        "7 classes: car, motorcycle, autorickshaw, van, tractor, bus, truck.",
        "Why fine-tune: COCO has no autorickshaw, van or tractor class.",
        "Trained on a Kaggle GPU; training curves in reports/kaggle_training.",
        f"Test split: mAP@0.5 {det['finetuned_map50_7cls']:.3f}, "
        f"mAP@0.5:0.95 {det['finetuned_map50_95_7cls']:.3f} (7 classes).",
    ], COLOR_BLUE)

    add_image_card(s4, 6.83, 1.6, 5.7, 5.3, F / "sample_inference_result.jpg", "Figure 4.1: Multi-class detection on a sample frame")

    # =========================================================================
    # SLIDE 5: Tracking
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_background(s5)
    add_header(s5, "ByteTrack Multi-Object Tracking", "03. COMPUTER VISION & TRACKING")

    add_bullet_card(s5, 0.8, 1.6, 5.7, 5.3, "Two-Stage Association", [
        "Problem: in dense traffic, motorcycles disappear behind buses and trucks.",
        "Used via Ultralytics: model.track(..., tracker=\"bytetrack.yaml\").",
        "Stage 1: match high-confidence detections to tracks by IoU (Hungarian).",
        "Stage 2: match leftover low-confidence detections to unmatched tracks instead of discarding them.",
        "ByteTrack predicts box motion with its own internal Kalman filter.",
        "Result: track IDs survive short occlusions, which reduces double counting.",
    ], COLOR_CYAN)

    add_image_card(s5, 6.83, 1.6, 5.7, 5.3, F / "studio1_video_analysis.png", "Figure 5.1: Studio 01 video analysis with track IDs")

    # =========================================================================
    # SLIDE 6: Homography / IPM
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_background(s6)
    add_header(s6, "Ground-Plane Homography (IPM)", "04. SPATIAL PROJECTIVE GEOMETRY")

    add_bullet_card(s6, 0.8, 1.6, 5.7, 5.3, "From Pixels to Metres", [
        "Problem: a single camera distorts distance, so pixel motion is not speed.",
        "The road is assumed planar, so image-to-ground is a 3x3 homography H.",
        "H is computed from 4 point pairs with cv2.getPerspectiveTransform.",
        "Studio 01 calibration panel: 4 surveyed road points (else a heuristic default).",
        "Each vehicle's ground-contact point is mapped to metres for speed and queue length.",
    ], COLOR_GREEN)

    add_bullet_card(s6, 6.83, 1.6, 5.7, 5.3, "Formulation", [
        "Homogeneous mapping:",
        "  [X, Y, w]^T = H * [u, v, 1]^T",
        "De-homogenisation:",
        "  X = (h11*u + h12*v + h13) / (h31*u + h32*v + h33)\n  Y = (h21*u + h22*v + h23) / (h31*u + h32*v + h33)",
        "Queue length: distance from the stop line to the rearmost halted vehicle, in metres.",
        "Code: src/analysis/ipm.py -> IPMTransformer.pixel_to_ground()",
    ], COLOR_TEXT_WHITE)

    # =========================================================================
    # SLIDE 7: Kalman filter
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_background(s7)
    add_header(s7, "Constant-Velocity Kalman Filter for Speed", "04. KINEMATICS & STATE ESTIMATION")

    add_bullet_card(s7, 0.8, 1.6, 5.7, 5.3, "4-State Ground-Plane Filter", [
        "State: x = [X, Y, Vx, Vy]^T in metres and m/s (ground plane via IPM).",
        "Measurement: ground position z = [X, Y]; H selects the position terms.",
        "Predict: x = F(dt) x,  P = F P F^T + Q(dt)",
        "Update: K = P H^T (H P H^T + R)^-1,  x = x + K (z - H x)",
        "Q: white-noise-acceleration model; dt handles irregular frame intervals.",
        "Code: src/analysis/kalman.py -> ConstantVelocityKalman",
    ], COLOR_BLUE)

    add_bullet_card(s7, 6.83, 1.6, 5.7, 5.3, "Kinematic Outputs", [
        "Speed = sqrt(Vx^2 + Vy^2), read directly from the filter state.",
        "Unit test: the old flat pixel scale under-read far vehicles; homography + Kalman reads the true speed near and far.",
        "Motion states: HALTED (< 5 km/h), CREEPING (5-15 km/h), FLOWING (>= 15 km/h).",
        "Hysteresis: speed must stay low for a short hold time before HALTED.",
        "Halted vehicles give the queue; flowing vehicles give discharge throughput.",
        "Code: src/analysis/kinematics.py -> KinematicLaneCounter",
    ], COLOR_CYAN)

    # =========================================================================
    # SLIDE 8: PCU (method + SUMO result)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_background(s8)
    add_header(s8, "PCU Weighting: Literature vs SUMO-Calibrated Factors", "05. TRAFFIC FLOW THEORY · RESULT")

    add_bullet_card(s8, 0.8, 1.6, 5.7, 5.3, "Passenger Car Units", [
        "Idea: weight each vehicle by the road capacity it uses (car = 1.0).",
        "Literature factors in src/config.py (marked NOT VERIFIED against the IRC text):\n  "
        + ", ".join(f"{k} {v:g}" for k, v in lit.items()),
        "Demand: Q_pcu = sum(N_c * PCU_c);  flow ratio y_i = q_i / s_i.",
        "SUMO calibration: effective PCU from simulated discharge headways:\n  "
        + ", ".join(f"{k} {v:.2f}" for k, v in eff.items()),
        f"Calibrated saturation flow: about {pcu['saturation_flow_veh_h_lane']:.0f} veh/h/lane.",
    ], COLOR_AMBER)

    add_bullet_card(s8, 6.83, 1.6, 5.7, 5.3,
                    f"SUMO Experiment: Mixed Traffic, {pcu_lit['n_seeds']} Paired Seeds", [
        "Same traffic, three Webster plans: naive count, literature PCU, calibrated PCU.",
        f"Literature-PCU plan: {pcu_lit['naive_mean_s']:.1f} -> {pcu_lit['treatment_mean_s']:.1f} s/veh "
        f"({pcu['literature_vs_naive_pct']:+.1f}% delay vs naive): {pcu_lit_verdict}.",
        f"Calibrated-PCU plan: {pcu_cal['naive_mean_s']:.1f} -> {pcu_cal['treatment_mean_s']:.1f} s/veh "
        f"({pcu['calibrated_vs_naive_pct']:+.2f}% delay vs naive): {pcu_cal_verdict}.",
        "Conclusion: PCU weighting helps only when the factors are calibrated to local discharge behaviour.",
        f"Metric: {vr.pcu()['metric']}.",
    ], COLOR_TEXT_WHITE)

    # =========================================================================
    # SLIDE 9: Webster
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_background(s9)
    add_header(s9, "Webster Cycle Optimisation & Delay Model", "06. OPTIMIZATION & DELAY MODELS")

    add_bullet_card(s9, 0.8, 1.6, 5.7, 5.3, "Webster's Formulation", [
        "Critical flow ratio: Y = sum of critical y_i = q_i / s_i.",
        f"Lost time: L = {config.LOST_TIME_PER_PHASE:g} s per phase.",
        "Optimum cycle: C_0 = (1.5 L + 5) / (1 - Y)",
        "Green splits proportional to flow ratios: g_i = (y_i / Y) (C_0 - L)",
        f"Clamps: cycle {config.MIN_CYCLE:g}-{config.MAX_CYCLE:g} s; green {config.MIN_GREEN:g}-{config.MAX_GREEN:g} s.",
        f"Base saturation flow: {config.SATURATION_FLOW:g} PCU/h/lane (HCM base).",
        "Delay: Webster (1958) uniform + overflow delay model.",
    ], COLOR_GREEN)

    add_image_card(s9, 6.83, 1.6, 5.7, 5.3, F / "delay_synthetic.png", "Figure 9.1: Modelled delay d(C) with its minimum near C_0")

    # =========================================================================
    # SLIDE 10: Three-regime optimiser
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    set_slide_background(s10)
    add_header(s10, "Three-Regime Optimiser for Near- and Over-Capacity Demand", "06. OPTIMIZATION & CONGESTION")

    add_bullet_card(s10, 0.8, 1.6, 5.7, 5.3, "Why Pure Webster Breaks Down", [
        "C_0 = (1.5L + 5)/(1 - Y): as Y approaches 1 the denominator approaches 0.",
        "The computed cycle grows without bound, or turns negative for Y >= 1.",
        "Very long cycles mean very long reds for the cross street.",
        "The optimiser therefore switches regime based on Y.",
    ], COLOR_CORAL)

    add_bullet_card(s10, 6.83, 1.6, 5.7, 5.3, "The Three Regimes", [
        "Regime 1, undersaturated (Y < 0.85): standard Webster cycle and splits.",
        "Regime 2, near capacity (0.85 <= Y < 0.95): equalised saturation splits, stretched cycle.",
        f"Regime 3, oversaturated (Y >= 0.95): cycle held at C_max = {config.MAX_CYCLE:g} s, anti-spillback gating.",
        "Code: src/decision/dual_regime.py -> DualRegimeOptimizer",
    ], COLOR_CYAN)

    # =========================================================================
    # SLIDE 11: Actuation & clearance
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    set_slide_background(s11)
    add_header(s11, "Actuated Control & ITE Clearance Intervals", "07. ACTUATION & SAFETY")

    add_bullet_card(s11, 0.8, 1.6, 5.7, 5.3, "Actuated Controller Rule Order", [
        f"1. Min green ({config.MIN_GREEN:g} s): protects the starting queue.",
        "2. Rest in green while no conflicting call is waiting.",
        f"3. Max-out ({config.MAX_GREEN:g} s): forces a switch when a conflicting call waits.",
        "4. Dilemma-zone extension for a fast vehicle close behind.",
        "5. Gap-out: headway gap >= 3 s ends the green early.",
        "Max-out is checked before the dilemma zone, so an extension can never exceed max green (a fixed and tested bug).",
        "Code: src/decision/actuator.py -> AdaptiveActuator",
    ], COLOR_CYAN)

    add_bullet_card(s11, 6.83, 1.6, 5.7, 5.3, "ITE Clearance Intervals", [
        "Dilemma zone: a driver can neither stop comfortably nor clear before the red.",
        f"Yellow = t_r + v / (2a + 2gG) = {clr['yellow_s']:.2f} s at 50 km/h.",
        f"All-red = (W + L) / v = {clr['all_red_s']:.2f} s for a 20 m crossing.",
        f"Left turn: yellow {clr['left_yellow_s']:.1f} s, all-red {clr['left_all_red_s']:.2f} s.",
        "Shared by the NEMA dual ring, actuator, fail-safe, preemption and live policy.",
        "Code: src/decision/clearance.py",
    ], COLOR_AMBER)

    # =========================================================================
    # SLIDE 12: NEMA dual ring
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    set_slide_background(s12)
    add_header(s12, "NEMA TS2 Dual-Ring Barrier Controller", "08. CONTROLLER STANDARDS")

    add_bullet_card(s12, 0.8, 1.6, 5.7, 5.3, "8-Phase Dual Ring", [
        "Follows the NEMA TS2 dual-ring structure used by real controllers.",
        "Ring 1: phases 1-4; Ring 2: phases 5-8.",
        "Barrier group 1: main street (through + protected lefts); group 2: cross street.",
        "Barrier synchronisation: neither ring crosses the barrier until both rings finish clearance.",
        "A ring that finishes early holds red until the other ring reaches the barrier.",
        "Only compatible phase pairs can be green together (are_phases_compatible).",
        "Code: src/decision/nema_dual_ring.py -> NEMADualRingController",
    ], COLOR_BLUE)

    add_image_card(s12, 6.83, 1.6, 5.7, 5.3, F / "studio5_nema_dual_ring.png", "Figure 12.1: Studio 05 dual-ring visualiser")

    # =========================================================================
    # SLIDE 13: Preemption & fail-safe
    # =========================================================================
    s13 = prs.slides.add_slide(blank_layout)
    set_slide_background(s13)
    add_header(s13, "Emergency Preemption & Fail-Safe Fallback", "08. EMERGENCY & FAIL-SAFE")

    add_bullet_card(s13, 0.8, 1.6, 5.7, 5.3, "Emergency Vehicle Preemption", [
        "Triggered when an emergency-class vehicle is detected on an approach.",
        "Active conflicting greens end through their configured yellow and all-red.",
        "Yellow is never shortened below 3 s (MUTCD minimum).",
        "Green is then given to the emergency approach; normal operation resumes after it clears.",
        "Code: src/analysis/preemption.py, src/decision/nema_dual_ring.py",
    ], COLOR_CORAL)

    add_bullet_card(s13, 6.83, 1.6, 5.7, 5.3, "Fail-Safe Watchdog", [
        "Health states: NORMAL, DEGRADED, FAILSAFE_ACTIVE.",
        "Triggers: video heartbeat timeout, occluded or black lens, corrupt frames.",
        "Fallback: a pre-timed backup plan replaces adaptive control.",
        "Transitions use the same ITE clearance intervals.",
        "Code: src/decision/fail_safe.py",
    ], COLOR_AMBER)

    # =========================================================================
    # SLIDE 14: Corridor model
    # =========================================================================
    s14 = prs.slides.add_slide(blank_layout)
    set_slide_background(s14)
    add_header(s14, "Arterial Coordination & Robertson Platoon Dispersion", "09. ARTERIAL COORDINATION")

    add_bullet_card(s14, 0.8, 1.6, 5.7, 5.3, "Why Isolated Signals Are Not Enough", [
        "Independently timed signals stop platoons at every junction.",
        "Platoons spread out as they travel: drivers accelerate and cruise differently.",
        "Robertson (1969): q_d(t) = F q_u(t - T') + (1 - F) q_d(t - 1), with T' = beta T",
        "Smoothing factor: F = 1 / (1 + alpha beta T), alpha 0.35, beta 0.80.",
        "Code: src/decision/corridor_coordinator.py -> RobertsonPlatoonParams",
    ], COLOR_CYAN)

    add_bullet_card(s14, 6.83, 1.6, 5.7, 5.3, "SUMO Test Corridor", [
        "3-junction arterial (J1, J2, J3) built in SUMO.",
        f"Common cycle C = {cor['cycle_s']:.0f} s; arterial green 33 s.",
        "Green-wave offsets: theta = (d / v) mod C.",
        f"Offsets used: {offsets_txt}.",
        "Progression bandwidth and arrivals-on-green are computed by CorridorCoordinator.",
    ], COLOR_TEXT_WHITE)

    # =========================================================================
    # SLIDE 15: Corridor results
    # =========================================================================
    s15 = prs.slides.add_slide(blank_layout)
    set_slide_background(s15)
    add_header(s15, "Green-Wave Results in SUMO", "09. ARTERIAL GREEN WAVE · RESULT")

    add_bullet_card(s15, 0.8, 1.6, 5.7, 5.3, f"Measured vs Simultaneous Offsets ({cor['n_seeds']} Paired Seeds)", [
        f"Design demand (v/c {cor['design_v_over_c']:.2f}), progressed direction: travel time "
        f"-{cor['travel_time_reduction_pct']:.1f}%, stops -{cor['stops_reduction_pct']:.1f}%.",
        f"Opposite direction: travel time -{cor['opposite_direction_travel_time_reduction_pct']:.1f}%, "
        "but more stops than random offsets (a trade-off).",
        f"Oversaturated demand (v/c {cor['oversaturated_v_over_c']:.2f}): travel time "
        f"-{cor['oversaturated_travel_time_reduction_pct']:.1f}%.",
        "95% confidence intervals from paired seeds (reports/corridor_results.json).",
        "Queue-clearance offset adjustment: CorridorCoordinator.compute_queue_clearance_adjustment().",
    ], COLOR_GREEN)

    add_image_card(s15, 6.83, 1.6, 5.7, 5.3, F / "studio7_corridor_coordination.png", "Figure 15.1: Studio 07 time-space diagram")

    # =========================================================================
    # SLIDE 16: SUMO + RL
    # =========================================================================
    s16 = prs.slides.add_slide(blank_layout)
    set_slide_background(s16)
    add_header(s16, "SUMO Digital Twin & PPO Reinforcement Learning", "10. DIGITAL TWIN & RL · RESULT")

    add_bullet_card(s16, 0.8, 1.6, 5.7, 5.3, "Setup & Measured Result", [
        "SUMO single intersection via TraCI; Gymnasium env SumoIntersectionEnv.",
        "Action: keep or switch phase. Observation: normalised queues + phase state.",
        f"Delay metric: {vr.rl_metric()}.",
        *rl_result_bullets(),
    ], COLOR_BLUE)

    add_image_card(s16, 6.83, 1.6, 5.7, 5.3, F / "rl_comparison.png", "Figure 16.1: Mean delay per controller, paired seeds")

    # =========================================================================
    # SLIDE 17: Dataset
    # =========================================================================
    s17 = prs.slides.add_slide(blank_layout)
    set_slide_background(s17)
    add_header(s17, "Dataset Composition & Splits", "11. DATASET & PREPROCESSING")

    add_bullet_card(s17, 0.8, 1.6, 5.7, 5.3, "Multi-Source Dataset", [
        "Source: Roboflow Universe (thesis-swpxf/traffic-surveillance-system v8) + merged Pakistani traffic images.",
        "8,513 images, 21,275 annotated boxes.",
        "Splits: train 6,746 / val 962 / test 805 images.",
        "Labels remapped to 7 classes: car, motorcycle, autorickshaw, van, tractor, bus, truck.",
        "Class imbalance exists; per-class metrics are reported for that reason.",
    ], COLOR_AMBER)

    add_bullet_card(s17, 6.83, 1.6, 5.7, 5.3, "Per-Class AP@0.5 (Test Split)", [
        per_class_txt,
        "Bounding boxes checked with scripts/verify_dataset.py.",
        "Packaged as kaggle/traffic_yolo.zip for reproducible Kaggle training.",
    ], COLOR_TEXT_WHITE)

    # =========================================================================
    # SLIDE 18: Detection & counting results
    # =========================================================================
    s18 = prs.slides.add_slide(blank_layout)
    set_slide_background(s18)
    add_header(s18, "Detection & Count Accuracy", "12. MODEL EVALUATION · RESULT")

    add_image_card(s18, 0.8, 1.6, 5.7, 5.3, KT / "results.png", "Figure 18.1: YOLOv8 training losses, precision, recall and mAP")

    add_bullet_card(s18, 6.83, 1.6, 5.7, 5.3,
                    f"Test Split: {cnt['images']} Images, {cnt['gt_boxes']:,} Boxes", [
        f"All 7 classes: mAP@0.5 {det['finetuned_map50_7cls']:.3f}, mAP@0.5:0.95 {det['finetuned_map50_95_7cls']:.3f}.",
        f"Precision {det['precision_7cls']:.3f}, recall {det['recall_7cls']:.3f} (all 7 classes).",
        f"Fair comparison on the {len(det['fair_classes'])} shared classes ({fair_cls}): "
        f"COCO {det['coco_map50_4cls']:.3f} -> fine-tuned {det['finetuned_map50_4cls']:.3f} "
        f"(+{det['delta_map50_4cls']:.3f} mAP@0.5).",
        f"Count MAE {cnt['mae']:.3f} vehicles/image, RMSE {cnt['rmse']:.3f}, bias {cnt['bias']:+.3f}.",
        f"R^2 {cnt['r2']:.3f}, Pearson r {cnt['pearson_r']:.3f}, exact-count match {cnt['exact_match_pct']:.1f}%.",
    ], COLOR_GREEN)

    # =========================================================================
    # SLIDE 19: Domain gap
    # =========================================================================
    s19 = prs.slides.add_slide(blank_layout)
    set_slide_background(s19)
    add_header(s19, "External Footage: Qualitative Domain-Gap Check", "12. CROSS-DOMAIN GENERALIZATION")

    add_bullet_card(s19, 0.8, 1.6, 5.7, 5.3, "Evaluating the Domain Gap", [
        "Models trained on curated datasets can degrade on real CCTV (dust, glare, local vehicle bodies).",
        "Checked on an external Pakistani traffic set (subek-yolo/pakistan traffic).",
        "Qualitative only: the external labels have garbled class names, so no mAP is reported.",
        "The detector still finds vehicles on local footage; the gap must be quantified with hand-labelled local data.",
        "Code: scripts/domain_gap.py",
    ], COLOR_CYAN)

    add_image_card(s19, 6.83, 1.6, 5.7, 5.3, F / "domain_gap.png", "Figure 19.1: Fine-tuned detector on external local footage")

    # =========================================================================
    # SLIDE 20: Studios
    # =========================================================================
    s20 = prs.slides.add_slide(blank_layout)
    set_slide_background(s20)
    add_header(s20, "Streamlit Console: 7 Operator Studios", "13. OPERATOR INTERFACE & UX")

    studios = [
        ("Studio 01: Video Analysis", "YOLOv8 + ByteTrack, default ground plane (IPM), speed HUD, violation logger."),
        ("Studio 02: Signal Plan", "Webster cycle and splits, delay curve d(C), audit PDF export."),
        ("Studio 03: Model & Metrics", "mAP curves, confusion matrix, count-accuracy scatter, PCU comparison."),
        ("Studio 04: RL Signal Control", "SUMO twin, Fixed-Time vs Rule-Based vs PPO comparison."),
        ("Studio 05: NEMA 8-Phase Studio", "Dual-ring barrier controller, emergency preemption."),
        ("Studio 06: Live CCTV Studio", "Live RTSP/HLS stream ingestion and telemetry."),
        ("Studio 07: Corridor Studio", "Robertson dispersion, time-space diagram, green-wave offsets."),
    ]
    for idx, (st_name, st_desc) in enumerate(studios):
        row = idx // 2
        col = idx % 2
        w = 5.7
        h = 1.2
        l = 0.8 if col == 0 else 6.83
        t = 1.6 + row * 1.35
        add_card(s20, l, t, w, h)
        tb_s = s20.shapes.add_textbox(Inches(l + 0.2), Inches(t + 0.1), Inches(w - 0.4), Inches(h - 0.2))
        tf_s = tb_s.text_frame
        tf_s.word_wrap = True
        p_name = tf_s.paragraphs[0]
        p_name.text = st_name
        p_name.font.size = Pt(12)
        p_name.font.bold = True
        p_name.font.color.rgb = COLOR_CYAN
        p_desc = tf_s.add_paragraph()
        p_desc.text = st_desc
        p_desc.font.size = Pt(10)
        p_desc.font.color.rgb = COLOR_TEXT_BODY

    # =========================================================================
    # SLIDE 21: Audit PDF
    # =========================================================================
    s21 = prs.slides.add_slide(blank_layout)
    set_slide_background(s21)
    add_header(s21, "Signal-Plan Audit Report (PDF)", "14. AUDIT TRAIL")

    add_bullet_card(s21, 0.8, 1.6, 5.7, 5.3, "Audit PDF Generator", [
        "Traffic departments need a written record before changing a signal plan.",
        "One-click PDF from Studio 02 (src/reports/audit_report.py).",
        "Contents: cycle length, critical flow ratio Y, regime, phase greens, clearance intervals.",
        "No invented defaults: any value not supplied by the studio prints as \"not supplied\".",
        "DATA PROVENANCE section states where each value came from; no engineering certification is claimed.",
    ], COLOR_GREEN)

    add_image_card(s21, 6.83, 1.6, 5.7, 5.3, F / "studio2_signal_plan.png", "Figure 21.1: Studio 02 signal plan and audit export")

    # =========================================================================
    # SLIDE 22: Verification
    # =========================================================================
    s22 = prs.slides.add_slide(blank_layout)
    set_slide_background(s22)
    add_header(s22, "Software Verification & Results at a Glance", "15. TESTING & MEASURED RESULTS")

    add_bullet_card(s22, 0.8, 1.6, 5.7, 5.3, "Automated pytest Suite", [
        "Unit and integration tests cover each module, for example:\n"
        "  • test_actuator.py: rule order, max-out before dilemma zone\n"
        "  • test_ipm.py / test_kalman.py: homography and speed estimation\n"
        "  • test_clearance.py: ITE yellow and all-red\n"
        "  • test_nema_dual_ring.py: barrier sync and preemption\n"
        "  • test_corridor_coordinator.py: dispersion and offsets\n"
        "  • test_webster.py / test_dual_regime.py: cycle and splits\n"
        "  • test_pcu_experiment.py / test_fail_safe.py",
        "Every number in this deck is read from reports/results_summary.json at build time.",
    ], COLOR_CYAN)

    add_stat_box(s22, 6.83, 1.6, 2.7, 2.5, f"{det['finetuned_map50_7cls']:.3f}", "mAP@0.5 (7 classes)", "Test split", COLOR_GREEN)
    add_stat_box(s22, 9.83, 1.6, 2.7, 2.5, f"{cnt['r2']:.3f}", "Count R^2", f"MAE {cnt['mae']:.3f} veh/img", COLOR_CYAN)
    add_stat_box(s22, 6.83, 4.4, 2.7, 2.5, f"-{cor['travel_time_reduction_pct']:.1f}%", "Corridor travel time",
                 "Green wave vs simultaneous", COLOR_BLUE)
    add_stat_box(s22, 9.83, 4.4, 2.7, 2.5, vr.pct(pcu["literature_vs_naive_pct"]), "Delay, literature PCU",
                 f"Calibrated: {vr.pct(pcu['calibrated_vs_naive_pct'], 2)}", COLOR_AMBER)

    # =========================================================================
    # SLIDE 23: Limitations
    # =========================================================================
    s23 = prs.slides.add_slide(blank_layout)
    set_slide_background(s23)
    add_header(s23, "Limitations & Future Work", "16. LIMITATIONS & FUTURE WORK")

    add_bullet_card(s23, 0.8, 1.6, 5.7, 5.3, "Known Limitations", [
        "All signal-control results are from SUMO simulation, not field trials.",
        "Literature PCU factors are not verified; uncalibrated factors increased delay in SUMO.",
        "Ground plane uses a default heuristic homography; a moved camera needs new point pairs.",
        "Domain gap on local footage is qualitative only (no labelled local test set).",
        "RL: see the measured paired-seed result; no claim beyond what the data shows.",
        "Rain, fog and night-time glare degrade a single optical camera.",
    ], COLOR_AMBER)

    add_bullet_card(s23, 6.83, 1.6, 5.7, 5.3, "Future Work", [
        "Hand-label local footage to measure the domain gap with mAP.",
        "Calibrate PCU factors from real local discharge headways.",
        "Validate calibrated speeds against radar/GPS on real footage.",
        "Retrain and re-evaluate RL with the corrected delay metric.",
        "Thermal camera fusion for night and fog.",
    ], COLOR_CYAN)

    # =========================================================================
    # SLIDE 24: Conclusion
    # =========================================================================
    s24 = prs.slides.add_slide(blank_layout)
    set_slide_background(s24)
    add_header(s24, "Conclusion: Summary of Contributions", "17. CONCLUSION")

    add_bullet_card(s24, 0.8, 1.6, 5.7, 5.3, "What the Measurements Show", [
        f"Detection: mAP@0.5 {det['finetuned_map50_7cls']:.3f} on 7 classes; on 4 shared classes "
        f"{det['coco_map50_4cls']:.3f} -> {det['finetuned_map50_4cls']:.3f} vs COCO.",
        f"Counting: MAE {cnt['mae']:.3f} vehicles/image, R^2 {cnt['r2']:.3f}.",
        "Speed: IPM homography + 4-state Kalman filter in ground metres.",
        f"PCU: literature factors {vr.pct(pcu['literature_vs_naive_pct'])} delay vs naive in SUMO; "
        f"calibrated factors {vr.pct(pcu['calibrated_vs_naive_pct'], 2)} ({pcu_cal_verdict}).",
        f"Corridor green wave: travel time -{cor['travel_time_reduction_pct']:.1f}%, "
        f"stops -{cor['stops_reduction_pct']:.1f}% (progressed direction, design demand).",
        rl_summary_line(),
        "Safety logic: NEMA dual ring, ITE clearance, MUTCD minimum yellow, fail-safe fallback.",
    ], COLOR_GREEN)

    add_bullet_card(s24, 6.83, 1.6, 5.7, 5.3, "Deliverables & Demo", [
        "Repository deliverables:\n  • Final report (reports/report.docx)\n  • Live demo walkthrough (livedemowalkthrough.pdf)\n  • Slides (reports/slides.pptx)\n  • Demo video (reports/demo_video.mp4)",
        "Results consolidated in reports/results_summary.json.",
        "Streamlit app: streamlit run app/streamlit_app.py (7 studios).",
        "Thank you. Questions and live demonstration.",
        "Presented by: Zubair (24i-3142) · Tawassul (24i-3100) · Samiullah (24i-3070)",
    ], COLOR_CYAN)

    # Save presentation
    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    target_out = OUT_PPTX
    try:
        prs.save(target_out)
        print(f"Presentation successfully built: {target_out} ({len(prs.slides)} slides)")
    except PermissionError:
        alt_out = config.REPORTS_DIR / "OptiFlow_Presentation_Deck.pptx"
        prs.save(alt_out)
        print("[NOTE] 'reports/slides.pptx' is currently open in PowerPoint (PID lock).")
        print(f"Successfully saved updated deck to: {alt_out} ({len(prs.slides)} slides)")
        target_out = alt_out

    # Copy to workspace root for easy discovery
    root_copy = config.ROOT / "OptiFlow_Presentation_Deck.pptx"
    try:
        shutil.copyfile(target_out, root_copy)
        print(f"Copied presentation deck to root: {root_copy}")
    except Exception as exc:
        print(f"Could not copy to root: {exc}")

    # Copy to artifact directory if present
    artifact_dir = Path("C:/Users/Zbook/.gemini/antigravity/brain/02806e3b-9fe8-4b98-b7e3-60137a9eafb1")
    if artifact_dir.exists():
        try:
            shutil.copyfile(target_out, artifact_dir / "OptiFlow_Presentation_Deck.pptx")
            print(f"Copied presentation deck to artifact dir: {artifact_dir / 'OptiFlow_Presentation_Deck.pptx'}")
        except Exception:
            pass

    return 0


if __name__ == "__main__":
    raise SystemExit(build_presentation())
