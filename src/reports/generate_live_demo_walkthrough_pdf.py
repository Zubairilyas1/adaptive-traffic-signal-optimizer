"""OptiFlow ITS - Live Demonstration Walkthrough & Algorithmic Defense Guide PDF Generator.

Compiled according to academic and municipal engineering standards:
- Strictly Monochrome / Black & White palette (zero decorative color tints)
- Times New Roman typography hierarchy (16pt Title, 14pt H2, 13pt H3, 12pt Body)
- Rigorous mathematical formulations, architectural placement, and comparative trade-offs
- System flowchart and component flowcharts (4-point IPM homography, 4-state Kalman, PCU, Webster, NEMA TS 2, Corridor)
- Every result figure is read at build time from src/reports/verified_results.py
  (reports/results_summary.json); nothing experimental is hardcoded
- Click-by-click live demonstration playbook for Streamlit studios
- Examiner viva defense cheat-sheet
- Two-pass NumberedCanvas for 'Page X of Y' dynamic stamping
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys
from typing import Any, List, Optional

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src import config
from src.reports import verified_results as vr
from src.reports.fonts import register_unicode_fonts  # noqa: E402

register_unicode_fonts()  # Greek symbols (α, θ, σ) need TrueType fonts


OUTPUT_DIR = config.ROOT / "reports"
OUTPUT_PDF_PATH = OUTPUT_DIR / "livedemowalkthrough.pdf"


def _change(pct_reduction: float) -> str:
    """Describe a pct_reduction (> 0 = lower than baseline) in words, whichever the sign."""
    if pct_reduction >= 0:
        return f"-{pct_reduction:.1f}% (reduced)"
    return f"+{-pct_reduction:.1f}% (increased)"


def _significance(ci95_abs: Any) -> str:
    lo, hi = ci95_abs
    if lo > 0 or hi < 0:
        return "95% CI excludes zero"
    return "not significant, 95% CI includes zero"


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas for dynamic total page count stamping and academic running headers."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: List[Any] = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, total_pages: int) -> None:
        # Suppress running header on cover/title page
        if self._pageNumber == 1:
            self.saveState()
            self.setFont("Times-Roman", 9)
            self.setFillColor(colors.HexColor("#333333"))
            self.drawString(54, 36, "OptiFlow ITS · Confidential Live Demo Walkthrough & Algorithmic Defense Guide")
            self.drawRightString(612 - 54, 36, f"Page 1 of {total_pages}")
            self.setStrokeColor(colors.HexColor("#666666"))
            self.setLineWidth(0.5)
            self.line(54, 48, 612 - 54, 48)
            self.restoreState()
            return

        self.saveState()
        self.setFont("Times-Italic", 8.5)
        self.setFillColor(colors.HexColor("#222222"))

        # Running Top Header
        self.drawString(54, 752, "OPTIFLOW ITS · LIVE DEMONSTRATION WALKTHROUGH & ALGORITHMIC DEFENSE MANUAL")
        self.drawRightString(612 - 54, 752, "VIVA & PRACTICAL WALKTHROUGH")
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 746, 612 - 54, 746)

        # Running Bottom Footer
        self.setFont("Times-Roman", 8.5)
        self.drawString(54, 36, "FAST-NUCES · DEPT. OF COMPUTER SCIENCE & ARTIFICIAL INTELLIGENCE · ITS LAB")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(612 - 54, 36, page_str)
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 48, 612 - 54, 48)

        self.restoreState()


class LiveDemoWalkthroughPDFGenerator:
    """Generates the authoritative Live Demonstration Walkthrough PDF."""

    def __init__(self, output_path: Path = OUTPUT_PDF_PATH) -> None:
        self.output_path = output_path
        self.doc = SimpleDocTemplate(
            str(self.output_path),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54,
        )
        self.styles = getSampleStyleSheet()
        self._init_custom_styles()

    def _init_custom_styles(self) -> None:
        self.styles.add(ParagraphStyle(
            name="AcademicTitle",
            fontName="Times-Bold",
            fontSize=16,
            leading=20,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=0,
            spaceAfter=6,
            keepWithNext=True,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicSubtitle",
            fontName="Times-Italic",
            fontSize=11.5,
            leading=15,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#222222"),
            spaceBefore=2,
            spaceAfter=8,
            keepWithNext=True,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicMeta",
            fontName="Times-Roman",
            fontSize=9.5,
            leading=13.5,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#333333"),
            spaceBefore=2,
            spaceAfter=10,
            keepWithNext=True,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicH1",
            fontName="Times-Bold",
            fontSize=13.5,
            leading=17.5,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=14,
            spaceAfter=6,
            keepWithNext=True,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicH2",
            fontName="Times-BoldItalic",
            fontSize=12,
            leading=15.5,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=11,
            spaceAfter=5,
            keepWithNext=True,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicH3",
            fontName="Times-Bold",
            fontSize=11,
            leading=14.5,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicBody",
            fontName="Times-Roman",
            fontSize=11,
            leading=14.5,
            alignment=TA_JUSTIFY,
            textColor=colors.black,
            spaceBefore=0,
            spaceAfter=5.5,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicBullet",
            fontName="Times-Roman",
            fontSize=11,
            leading=14.5,
            alignment=TA_LEFT,
            leftIndent=16,
            firstLineIndent=-10,
            textColor=colors.black,
            spaceBefore=2,
            spaceAfter=3.5,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicEquation",
            fontName="Times-BoldItalic",
            fontSize=10.5,
            leading=14,
            alignment=TA_CENTER,
            textColor=colors.black,
            spaceBefore=3,
            spaceAfter=3,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicAnnotation",
            fontName="Times-Italic",
            fontSize=9.5,
            leading=12.5,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#222222"),
            spaceBefore=2,
            spaceAfter=4,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicTableCell",
            fontName="Times-Roman",
            fontSize=9,
            leading=12,
            alignment=TA_LEFT,
            textColor=colors.black,
        ))

        self.styles.add(ParagraphStyle(
            name="AcademicTableHead",
            fontName="Times-Bold",
            fontSize=9.5,
            leading=12.5,
            alignment=TA_LEFT,
            textColor=colors.black,
        ))

        self.styles.add(ParagraphStyle(
            name="CodeBlock",
            fontName="Courier",
            fontSize=7.2,
            leading=9.2,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=2,
            spaceAfter=4,
        ))

        self.styles.add(ParagraphStyle(
            name="ScriptAction",
            fontName="Times-Bold",
            fontSize=10,
            leading=13,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=3,
            spaceAfter=2,
            keepWithNext=True,
        ))

        self.styles.add(ParagraphStyle(
            name="ScriptSpeech",
            fontName="Times-Italic",
            fontSize=10.5,
            leading=14,
            alignment=TA_LEFT,
            leftIndent=14,
            textColor=colors.HexColor("#111111"),
            spaceBefore=1,
            spaceAfter=5,
        ))

    def _build_story(self) -> List[Any]:
        story: List[Any] = []

        # ------------------------------------------------------------------
        # Verified figures, read from reports/results_summary.json at build time
        # ------------------------------------------------------------------
        det = vr.detection()
        cnt = vr.counting()
        cor = vr.corridor_headline()
        pcu_h = vr.pcu_headline()
        clr = vr.clearance()
        rl = vr.rl_paired()
        rl_metric = vr.rl_metric()

        fair_classes = ", ".join(det["fair_classes"])
        n_fair = len(det["fair_classes"])
        n_cls = len(det["per_class"])
        det_7 = f"{det['finetuned_map50_7cls']:.3f}"
        det_7_95 = f"{det['finetuned_map50_95_7cls']:.3f}"
        det_coco4 = f"{det['coco_map50_4cls']:.3f}"
        det_ft4 = f"{det['finetuned_map50_4cls']:.3f}"
        det_delta4 = f"{det['delta_map50_4cls']:+.3f}"

        cor_tt = _change(cor["travel_time_reduction_pct"])
        cor_stops = _change(cor["stops_reduction_pct"])
        cor_opp = _change(cor["opposite_direction_travel_time_reduction_pct"])
        cor_over = _change(cor["oversaturated_travel_time_reduction_pct"])
        cor_off = ", ".join(f"{k} {v:.0f} s" for k, v in cor["offsets_s"].items())
        cor_seeds = cor["n_seeds"]

        lit_pct = pcu_h["literature_vs_naive_pct"]
        cal_pct = pcu_h["calibrated_vs_naive_pct"]
        lit_txt = (f"{abs(lit_pct):.1f}% {'more' if lit_pct > 0 else 'less'} delay than naive counting "
                   f"({_significance(pcu_h['literature_ci95_abs'])})")
        cal_txt = (f"{abs(cal_pct):.1f}% {'more' if cal_pct > 0 else 'less'} delay than naive counting "
                   f"({_significance(pcu_h['calibrated_ci95_abs'])})")
        eff = pcu_h["effective_pcu"]
        eff_txt = ", ".join(f"{k} {v:.2f}" for k, v in eff.items() if k != "car")
        sat_cal = f"{pcu_h['saturation_flow_veh_h_lane']:.0f}"
        lit_pcu = config.PCU_FACTORS
        lit_pcu_txt = (f"Car={lit_pcu['car']:g}, Moto={lit_pcu['motorcycle']:g}, "
                       f"Rickshaw={lit_pcu['autorickshaw']:g}, Bus/Truck={lit_pcu['bus']:g}")

        y_s = f"{clr['yellow_s']:.2f}"
        ar_s = f"{clr['all_red_s']:.2f}"
        ly_s = f"{clr['left_yellow_s']:.2f}"
        lar_s = f"{clr['left_all_red_s']:.2f}"

        min_g = f"{config.MIN_GREEN:g}"
        max_g = f"{config.MAX_GREEN:g}"
        min_c = f"{config.MIN_CYCLE:g}"
        max_c = f"{config.MAX_CYCLE:g}"
        lost = f"{config.LOST_TIME_PER_PHASE:g}"
        sat = f"{config.SATURATION_FLOW:g}"

        rl_ctrls = [c for c in ("PPO v2", "PPO", "Rule-Based") if c in rl.get("normal", {})]
        rl_sents = [vr.rl_sentence(c, s) for c in rl_ctrls for s in ("normal", "stress") if c in rl.get(s, {})]
        rl_n = rl[next(iter(rl))][rl_ctrls[0]]["n_seeds"] if rl_ctrls else 0
        rl_bullets = "<br/>".join(f"- {s}" for s in rl_sents)

        # ======================================================================
        # 1. FRONT MATTER & COVER
        # ======================================================================
        story.append(Paragraph(
            "OptiFlow ITS: Practical Demonstration Walkthrough & Algorithmic Defense Manual",
            self.styles["AcademicTitle"],
        ))
        story.append(Paragraph(
            "A Presentation Script for Live Evaluator Walkthroughs, Codebase Architecture Mapping, Mathematical Formulations, and Step-by-Step Flowcharts",
            self.styles["AcademicSubtitle"],
        ))
        story.append(Paragraph(
            "<b>Engineering Capstone &amp; Academic Viva Defense Manual</b><br/>"
            "FAST National University of Computer and Emerging Sciences · Department of Computer Science &amp; AI<br/>"
            "<b>Project Authors:</b> Zubair (24i-3142) · Tawassul (24i-3100) · Samiullah (24i-3070)<br/>"
            "Format: Strict 12pt Times New Roman Monochromatic Specification · Rev 6.0 · "
            "All result figures are read from <code>reports/results_summary.json</code> when this PDF is built.",
            self.styles["AcademicMeta"],
        ))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.black, spaceBefore=4, spaceAfter=10))

        # Executive Abstract
        story.append(Paragraph("<b>DOCUMENT PURPOSE &amp; EXECUTIVE SUMMARY</b>", self.styles["AcademicH3"]))
        abstract_text = (
            "When defending the <b>OptiFlow Intelligent Transportation System (ITS)</b> before an evaluation panel, "
            "a candidate must bridge the gap between theoretical concepts and the software that implements them. "
            "The central question addressed in this manual is: <i>'Walk me through your concepts with this project practically: "
            "WHERE in your project is this happening, and HOW?'</i> "
            "It provides: (1) an end-to-end system flowchart and component flowcharts for each algorithmic mechanism; "
            "(2) a cross-reference linking each formulation to the Python module and function that implements it; "
            "(3) a click-by-click demonstration playbook for the Streamlit studios; "
            "(4) speech templates for explaining each concept; and "
            "(5) a Viva Defense Matrix addressing twelve likely examiner questions. "
            "Every experimental number in this document is taken from the measured results file at build time; "
            "where a result is unfavourable (for example the reinforcement-learning benchmark or the literature PCU factors), "
            "the document reports it as measured."
        )
        story.append(Paragraph(abstract_text, self.styles["AcademicBody"]))
        story.append(Spacer(1, 8))

        # ======================================================================
        # 2. SECTION 1: MASTER SYSTEM ARCHITECTURE FLOWCHART
        # ======================================================================
        story.append(Paragraph("1. Master System Architecture Flowchart", self.styles["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=6))

        p_arch = (
            "The OptiFlow architecture goes beyond decoupled counting: detections are tracked, mapped to the ground plane, "
            "converted to PCU demand, and fed to a signal-timing optimiser and phase controller. The pipeline is organised "
            "into the operational tiers depicted below:"
        )
        story.append(Paragraph(p_arch, self.styles["AcademicBody"]))

        master_flowchart = (
            "+---------------------------------------------------------------------------------------------------------+\n"
            "|                                       OPTIFLOW MASTER SYSTEM PIPELINE                                   |\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "                                                     |\n"
            "                                                     v\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "| TIER 1: PERCEPTION & TRACKING                                                                           |\n"
            "| Input: Recorded clip / uploaded video / RTSP stream                                                     |\n"
            f"|   [YOLOv8n fine-tuned, {n_cls} classes] ------> Bounding Boxes B_i = (u_min, v_min, u_max, v_max, cls, conf)  |\n"
            "|                                                      |                                                  |\n"
            "|   [ByteTrack (Ultralytics bytetrack.yaml)] ----> Persistent track IDs (internal box-motion Kalman)      |\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "                                                     |\n"
            "                                                     v\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "| TIER 2: GROUND-PLANE MAPPING & KINEMATIC STATE                                                          |\n"
            "|   [4-Point IPM Homography] ------------------> H = cv2.getPerspectiveTransform(4 pixel, 4 ground pts)   |\n"
            "|   [4-State CV Kalman in metres] -------------> x_k = [X, Y, Vx, Vy]^T  --> speed (km/h)                 |\n"
            "|   [Motion State] ----------------------------> HALTED (< 5 km/h) | CREEPING | FLOWING (>= 15 km/h)      |\n"
            "|   [Geometric ROI Polygon Testing] ------------> Approach & Lane Assignment                              |\n"
            f"|{'   [PCU Weighting (literature, config)] ------> Q_pcu = sum(N_c * PCU_c)':<105}|\n"
            f"|{'      Literature factors (NOT VERIFIED): ' + lit_pcu_txt:<105}|\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "                                                     |\n"
            "                                                     v\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "| TIER 3: THREE-REGIME SIGNAL TIMING OPTIMISER (src/decision/dual_regime.py)                              |\n"
            "| Critical Flow Ratio: Y = sum(max(q_i / s_i))                                                            |\n"
            "|   +---------------------------------------+----------------------------------+---------------------+    |\n"
            "|   | Undersaturated (Y < 0.85)             | Near-Capacity (0.85 <= Y < 0.95) | Oversaturated (Y>=.95)|  |\n"
            "|   | Webster Optimum C_0 = (1.5L+5)/(1-Y)  | Stretched cycle, equalised x_i   | Anti-Spillback Gating|   |\n"
            f"|   | Split: g_i = (y_i / Y) * (C_0 - L)    | Bounded by C_max                 | C = C_max = {max_c}s    |    |\n"
            "|   +---------------------------------------+----------------------------------+---------------------+    |\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "                                  |                                       |\n"
            "                                  v                                       v\n"
            "+----------------------------------------------------+ +--------------------------------------------------+\n"
            "| TIER 4: NEMA TS 2 DUAL-RING BARRIER CONTROLLER     | | TIER 5: MULTI-JUNCTION ARTERIAL COORDINATION     |\n"
            "| Ring 1 (Phases 1-4) || Ring 2 (Phases 5-8)         | | Robertson Platoon Dispersion:                    |\n"
            "|   - Concurrent Dual-Ring Execution                 | |   q2(t+T) = F*q1(t) + (1-F)*q2(t+T-1)            |\n"
            "|   - Gap-Out on passage headway                     | | Green-wave offsets: theta_j = (d_j / v) mod C    |\n"
            f"|{'   - ITE clearance: Y ' + y_s + 's + R_all ' + ar_s + 's':<52}| |{'   SUMO, design demand, ' + str(cor_seeds) + ' paired seeds:':<50}|\n"
            f"|{'   - Barrier Synchronization Lock':<52}| |{'   Travel time ' + cor_tt:<50}|\n"
            f"|{'   - Emergency Preemption':<52}| |{'   Stops       ' + cor_stops:<50}|\n"
            "+----------------------------------------------------+ +--------------------------------------------------+\n"
            "                                  |                                       |\n"
            "                                  +-------------------+-------------------+\n"
            "                                                      |\n"
            "                                                      v\n"
            "+---------------------------------------------------------------------------------------------------------+\n"
            "| TIER 6: SOFTWARE FAIL-SAFE WATCHDOG (src/decision/fail_safe.py)                                         |\n"
            "| Health Monitor: frame heartbeat (> 2.0 s timeout) & low-variance (occluded/black) frame check           |\n"
            "|   - NORMAL: adaptive actuation                                                                          |\n"
            "|   - DEGRADED: intermittent frame latency, monitoring                                                    |\n"
            "|   - FAILSAFE_ACTIVE: pre-timed fixed-cycle fallback with full yellow + all-red clearance                |\n"
            "+---------------------------------------------------------------------------------------------------------+"
        )
        story.append(Preformatted(master_flowchart, self.styles["CodeBlock"]))
        story.append(Spacer(1, 8))

        # ======================================================================
        # 3. SECTION 2: SYSTEM QUICK-REFERENCE & CODEBASE MAPPING MATRIX
        # ======================================================================
        story.append(Paragraph("2. Evaluator Quick-Reference & Codebase Mapping Matrix", self.styles["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=6))

        p_mat = (
            "During a live defense, examiners frequently challenge candidates to point directly to the code that executes "
            "a specific claim. Table 2.1 maps each concept to its Streamlit page, Python source file, "
            "primary function, and demonstration action."
        )
        story.append(Paragraph(p_mat, self.styles["AcademicBody"]))

        def _row(concept: str, studio: str, src: str, fn: str, action: str) -> list:
            return [
                Paragraph(f"<b>{concept}</b>", self.styles["AcademicTableCell"]),
                Paragraph(studio, self.styles["AcademicTableCell"]),
                Paragraph(f"<code>{src}</code>", self.styles["AcademicTableCell"]),
                Paragraph(f"<code>{fn}</code>", self.styles["AcademicTableCell"]),
                Paragraph(action, self.styles["AcademicTableCell"]),
            ]

        map_data = [
            [
                Paragraph("<b>System Concept</b>", self.styles["AcademicTableHead"]),
                Paragraph("<b>Streamlit Studio</b>", self.styles["AcademicTableHead"]),
                Paragraph("<b>Primary Source File</b>", self.styles["AcademicTableHead"]),
                Paragraph("<b>Key Class / Function</b>", self.styles["AcademicTableHead"]),
                Paragraph("<b>Live Demo Trigger</b>", self.styles["AcademicTableHead"]),
            ],
            _row("YOLOv8 Detection &amp; ByteTrack", "Studio 01 · Video Analysis",
                 "src/models/detector.py<br/>src/inference/analyze_video.py",
                 "VehicleDetector.track_video()<br/>count_clip()",
                 "Click 'Execute Video Analysis &amp; Generate Plan' &amp; inspect boxes and track IDs."),
            _row("4-Point IPM Homography", "Studio 01 · Video Analysis",
                 "src/analysis/ipm.py<br/>src/analysis/ipm_calibration.py",
                 "IPMTransformer.pixel_to_ground()<br/>MultiApproachIPM",
                 "Point to the 'Max Queue Backlog' tile (metres, via IPM). Open the calibration panel to mark 4 road points; otherwise a heuristic default ground plane is used."),
            _row("4-State CV Kalman Filter", "Studio 01 · Video Analysis",
                 "src/analysis/kalman.py<br/>src/analysis/kinematics.py",
                 "ConstantVelocityKalman<br/>VehicleKinematics.update()",
                 "Inspect speed vectors (km/h) in the annotated-video HUD."),
            _row("PCU Weighting", "Studio 01 &amp; Studio 03",
                 "src/analysis/pcu.py<br/>src/config.py",
                 "class_pcu()<br/>approach_pcu()",
                 "Studio 03 tab 'PCU Weighting Ablation': naive vs PCU green allocation."),
            _row("Webster Cycle &amp; Splits", "Studio 02 · Signal Plan",
                 "src/decision/webster.py<br/>src/decision/dual_regime.py",
                 "webster_cycle()<br/>DualRegimeOptimizer.optimize()",
                 "Inspect KPI tiles and the 'Delay Comparison Chart' tab with the Webster d(C) curve."),
            _row("Municipal Audit Report", "Studio 02 · Signal Plan",
                 "src/reports/audit_report.py",
                 "generate_municipal_pdf_report()",
                 "Click 'Municipal Audit Report (PDF)' in the 'Green Allocation Table' tab."),
            _row("PPO RL in SUMO", "Studio 04 · RL Control",
                 "src/rl/train.py<br/>src/rl/evaluate.py<br/>src/sumo/env.py",
                 "train_ppo()<br/>evaluate_controllers()<br/>SumoIntersectionEnv",
                 "Open 'Empirical Benchmarks': paired-seed delay vs Fixed-Time from rl_comparison.json."),
            _row("NEMA TS 2 Dual-Ring", "Studio 05 · NEMA Studio",
                 "src/decision/nema_dual_ring.py",
                 "NEMADualRingController.step()<br/>default_timing_configs()",
                 "Click 'Step (1.0s)' &amp; observe the 'Barrier Synchronization' tile."),
            _row("Emergency Preemption", "Studio 05 · NEMA Studio",
                 "src/decision/nema_dual_ring.py",
                 "step(preemption_call=...)<br/>_handle_preemption_step()",
                 "Select Phase 4 corridor &amp; click 'Dispatch Preemption Clearance'."),
            _row("Robertson Platoon Dispersion", "Studio 07 · Corridor Studio",
                 "src/decision/corridor_coordinator.py",
                 "RobertsonPlatoonParams<br/>progression_bandwidth_s()",
                 "Inspect the green band in the Time-Space Diagram tab."),
            _row("Queue-Clearance Offset", "Studio 07 · Corridor Studio",
                 "src/decision/corridor_coordinator.py",
                 "compute_queue_clearance_adjustment()",
                 "Adjust the 'Junction 2 Queue (m)' slider &amp; observe the offset advance."),
            _row("Fail-Safe Watchdog", "Architecture (code)",
                 "src/decision/fail_safe.py",
                 "NEMAFailSafeWatchdog.evaluate()<br/>HealthState",
                 "Explain heartbeat timeout and pre-timed fallback (software)."),
        ]

        t_map = Table(map_data, colWidths=[90, 85, 115, 110, 104])
        t_map.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#444444")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(t_map)
        story.append(Spacer(1, 10))

        # ======================================================================
        # 4. SECTION 3: COMPONENT-LEVEL FLOWCHARTS & MATHEMATICAL FORMULATIONS
        # ======================================================================
        story.append(Paragraph("3. Detailed Component Flowcharts & Mathematical Foundations", self.styles["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=6))

        # --- 3.1 4-Point IPM Homography ---
        story.append(Paragraph("3.1 4-Point Planar Homography & Inverse Perspective Mapping (IPM)", self.styles["AcademicH2"]))
        p_ipm = (
            "<b>Physical Problem:</b> Perspective distortion in angled traffic cameras compresses distance non-linearly: "
            "a pixel near the horizon covers far more road than a pixel in the foreground. A single flat pixel-to-metre scale "
            "therefore reads the same real speed differently near and far from the camera.<br/>"
            "<b>Solution &amp; Algorithm:</b> OptiFlow maps camera image coordinates <b>x</b> = [u, v, 1]<sup>T</sup> to ground-plane "
            "coordinates <b>X</b> = [X, Y, 1]<sup>T</sup> in metres with a 3x3 planar homography computed from four point pairs "
            "by OpenCV's <code>cv2.getPerspectiveTransform</code>."
        )
        story.append(Paragraph(p_ipm, self.styles["AcademicBody"]))

        ipm_flowchart = (
            "+---------------------------------------------------------------------------------------------------+\n"
            "|               4-POINT IPM HOMOGRAPHY CALCULATION FLOWCHART                                        |\n"
            "+---------------------------------------------------------------------------------------------------+\n"
            "   [Camera Frame Points (u, v)]                 [Ground-Plane Points (X, Y) in metres]\n"
            "            |                                                         |\n"
            "            v                                                         v\n"
            "   Order: Top-Left, Top-Right, Bottom-Right, Bottom-Left  (IPMCalibration)\n"
            "   Studio 01: calibration panel (4 surveyed points) or a heuristic default scaled to the frame\n"
            "                                              |\n"
            "                                              v\n"
            "                         H = cv2.getPerspectiveTransform(image_points, ground_points)\n"
            "                         (exact solution for 4 correspondences; H in R^{3x3})\n"
            "                                              |\n"
            "                                              v\n"
            "                         Inverse Perspective Mapping (IPMTransformer.pixel_to_ground):\n"
            "                         [X_raw, Y_raw, Z_scale]^T = H * [u_det, v_det, 1]^T\n"
            "                         X_metric = X_raw / Z_scale  (metres)\n"
            "                         Y_metric = Y_raw / Z_scale  (metres)\n"
            "                                              |\n"
            "                                              v\n"
            "                         Uses: distance_to_stopline_meters(), compute_queue_length_meters(),\n"
            "                               ground positions fed to the Kalman filter (Section 3.2)\n"
            "+---------------------------------------------------------------------------------------------------+"
        )
        story.append(Preformatted(ipm_flowchart, self.styles["CodeBlock"]))

        story.append(Paragraph("<b>Code Placement:</b> <code>src/analysis/ipm.py</code> · Class: <code>IPMTransformer</code> (<code>pixel_to_ground()</code>, <code>compute_queue_length_meters()</code>) &amp; <code>src/analysis/ipm_calibration.py</code> · <code>MultiApproachIPM</code>", self.styles["AcademicAnnotation"]))
        story.append(Paragraph("<b>Scope and Limits:</b> The mapping is exact only for points on the road plane, and its metric accuracy depends on how well the four ground points match the real scene. Studio 01's calibration panel lets the operator enter four surveyed road points; without them a heuristic default is used and metres and km/h are approximate; per-approach configurations can be saved and loaded through <code>MultiApproachIPM</code>.", self.styles["AcademicBody"]))
        story.append(Spacer(1, 6))

        # --- 3.2 4-State Constant-Velocity Kalman Filter ---
        story.append(Paragraph("3.2 4-State Constant-Velocity Kalman Filter & Kinematic State Estimation", self.styles["AcademicH2"]))
        p_kal = (
            "<b>Physical Problem:</b> Bounding-box detections jitter and drop out under occlusion. Differentiating raw positions "
            "frame-to-frame yields noisy velocities, which would misclassify moving and stopped vehicles.<br/>"
            "<b>Solution &amp; Algorithm:</b> Two filters are involved. ByteTrack (via Ultralytics) keeps its own internal Kalman "
            "filter for box motion to associate detections into tracks. Separately, OptiFlow runs a 4-state constant-velocity "
            "Kalman filter on each track's ground-plane position: <b>x</b> = [X, Y, V<sub>x</sub>, V<sub>y</sub>]<sup>T</sup> in metres and m/s."
        )
        story.append(Paragraph(p_kal, self.styles["AcademicBody"]))

        kalman_flowchart = (
            "+---------------------------------------------------------------------------------------------------+\n"
            "|                     4-STATE METRIC KALMAN FILTER FLOWCHART (src/analysis/kalman.py)               |\n"
            "+---------------------------------------------------------------------------------------------------+\n"
            "  State Vector: x_k = [X, Y, Vx, Vy]^T  (metres, m/s)   Measurement: z_k = [X, Y]^T from IPM\n"
            "                                              |\n"
            "                                              v\n"
            "  [STEP 1: PREDICT]\n"
            "  x_{k|k-1} = F * x_{k-1|k-1}          P_{k|k-1} = F * P_{k-1|k-1} * F^T + Q\n"
            "  F (constant velocity) = [ I_2  dt*I_2 ]\n"
            "                          [  0    I_2   ]\n"
            "  Q = sigma_a^2 * [[dt^4/4 I, dt^3/2 I], [dt^3/2 I, dt^2 I]]   (white-noise acceleration, sigma_a = 3.0)\n"
            "                                              |\n"
            "                                              v\n"
            "  [STEP 2: UPDATE]\n"
            "  Innovation:            y_k = z_k - H * x_{k|k-1}          (H selects X, Y)\n"
            "  Innovation Covariance: S_k = H * P_{k|k-1} * H^T + R      (R = sigma_m^2 * I, sigma_m = 0.5 m)\n"
            "  Kalman Gain:           K_k = P_{k|k-1} * H^T * S_k^{-1}\n"
            "  State Update:          x_{k|k} = x_{k|k-1} + K_k * y_k\n"
            "  Covariance Update:     P_{k|k} = (I - K_k * H) * P_{k|k-1}\n"
            "                                              |\n"
            "                                              v\n"
            "  Speed: v = sqrt(Vx^2 + Vy^2) * 3.6  (km/h)\n"
            "  Motion State (src/analysis/kinematics.py): HALTED < 5 km/h (held 0.5 s) | CREEPING | FLOWING >= 15 km/h\n"
            "+---------------------------------------------------------------------------------------------------+"
        )
        story.append(Preformatted(kalman_flowchart, self.styles["CodeBlock"]))

        story.append(Paragraph("<b>Code Placement:</b> <code>src/analysis/kalman.py</code> · Class: <code>ConstantVelocityKalman</code>; used by <code>src/analysis/kinematics.py</code> · <code>VehicleKinematics</code> &amp; <code>KinematicLaneCounter</code>", self.styles["AcademicAnnotation"]))
        story.append(Paragraph("<b>Physical Significance:</b> Filtering in ground metres rather than pixels means the process noise <b>Q</b> is expressed as a physical acceleration spread and the measurement noise <b>R</b> as a position error in metres. A unit test (<code>tests/test_kalman.py</code>) checks that a vehicle at constant real speed reads the same speed near and far from the camera with the homography plus Kalman filter, whereas a flat pixel scale does not.", self.styles["AcademicBody"]))
        story.append(Spacer(1, 6))

        # --- 3.3 Saturation Flow & PCU Weighting ---
        story.append(Paragraph("3.3 Saturation Flow & Passenger Car Unit (PCU) Transformation", self.styles["AcademicH2"]))
        p_pcu = (
            "<b>Physical Problem:</b> Treating every detected object as one unit ignores that heavy vehicles and two-wheelers "
            "discharge differently from cars. In mixed South Asian traffic the vehicle mix varies strongly between approaches.<br/>"
            "<b>Solution &amp; Algorithm:</b> OptiFlow converts class counts to PCU demand using literature factors from "
            f"<code>src/config.py</code> ({lit_pcu_txt}). These factors are marked NOT VERIFIED in the code: they are literature "
            "values, not checked against a primary standard. A SUMO calibration experiment (Section 3.3, note below) measured how they "
            "compare with effective discharge behaviour."
        )
        story.append(Paragraph(p_pcu, self.styles["AcademicBody"]))

        pcu_flowchart = (
            "+---------------------------------------------------------------------------------------------------+\n"
            "|               SATURATION FLOW & PCU WEIGHTING FLOWCHART                                           |\n"
            "+---------------------------------------------------------------------------------------------------+\n"
            "  Detected Vehicle Objects in Approach ROI: {Class_1: N_1, Class_2: N_2, ..., Class_K: N_K}\n"
            "                                              |\n"
            "                                              v\n"
            "  [PCU TRANSFORMATION (src/analysis/pcu.py)]\n"
            f"  Literature PCU factors (config.PCU_FACTORS, NOT VERIFIED): {lit_pcu_txt}\n"
            "  Total Equivalent Demand:  Q_PCU = sum_{c in Classes} ( N_c * PCU_c )\n"
            "  Hourly Flow Rate:         q_i = (Q_PCU / T_aggregation_sec) * 3600  (PCU / hour)\n"
            "                                              |\n"
            "                                              v\n"
            "  [SATURATION FLOW]\n"
            f"  Default: s = {sat} PCU/h/lane (HCM base value, config.SATURATION_FLOW)\n"
            "  Optional headway calibrator (src/analysis/saturation.py, SaturationFlowCalibrator):\n"
            "      record departures; skip queue positions 1-3; keep headways in [0.8, 4.0] s\n"
            "      smoothed headway h_bar (EMA, alpha 0.25);  s = 3600 / h_bar, clamped to [1200, 2400]\n"
            "                                              |\n"
            "                                              v\n"
            "  Flow Ratio Formulation: y_i = q_i / s_i  (Dimensionless demand/capacity ratio)\n"
            "+---------------------------------------------------------------------------------------------------+"
        )
        story.append(Preformatted(pcu_flowchart, self.styles["CodeBlock"]))

        story.append(Paragraph("<b>Code Placement:</b> <code>src/analysis/pcu.py</code> · <code>class_pcu()</code>, <code>approach_pcu()</code> &amp; <code>src/analysis/saturation.py</code> · <code>SaturationFlowCalibrator.get_saturation_flow()</code>", self.styles["AcademicAnnotation"]))
        story.append(Paragraph(
            "<b>Measured Result (SUMO PCU experiment):</b> Calibrating discharge headways in SUMO gives effective PCUs of "
            f"{eff_txt} (car = 1) and a saturation flow of about {sat_cal} veh/h/lane. On the same mixed traffic with paired seeds, "
            f"the Webster plan built with the literature PCU factors gave {lit_txt}, while the plan built with the calibrated "
            f"factors gave {cal_txt}. Conclusion: PCU weighting only helps when the factors are calibrated to local discharge behaviour.",
            self.styles["AcademicBody"]))
        story.append(Spacer(1, 6))

        # --- 3.4 Webster Delay Optimization & Three-Regime Gating ---
        story.append(Paragraph("3.4 Webster Delay Optimization & Three-Regime Operational Gating", self.styles["AcademicH2"]))
        p_web = (
            "<b>Physical Problem:</b> Below capacity, delay is minimised by Webster's optimum cycle. As the critical flow ratio Y "
            "approaches 1, the Webster formula C<sub>0</sub> = (1.5L + 5)/(1 - Y) grows without bound, so it cannot be applied blindly "
            "under congestion.<br/>"
            "<b>Solution &amp; Algorithm:</b> OptiFlow uses a three-regime optimiser: standard Webster below Y = 0.85, a stretched "
            "cycle between 0.85 and 0.95, and an anti-spillback gating mode at C<sub>max</sub> above 0.95. Delay is evaluated with "
            "Webster's 1958 delay model (uniform plus overflow terms)."
        )
        story.append(Paragraph(p_web, self.styles["AcademicBody"]))

        webster_flowchart = (
            "+---------------------------------------------------------------------------------------------------+\n"
            "|               THREE-REGIME WEBSTER OPTIMIZATION FLOWCHART                                         |\n"
            "+---------------------------------------------------------------------------------------------------+\n"
            "  Input: Critical Flow Ratios y_i = q_i / s_i across all phases i in {1, ..., P}\n"
            "  Calculate Critical Intersection Flow Ratio: Y = sum_{p in CriticalPhases} ( y_p )\n"
            f"  Total Lost Time per Cycle: L = P * {lost} s  (config.LOST_TIME_PER_PHASE)\n"
            "                                              |\n"
            "                                              v\n"
            "                        [EVALUATE CONGESTION REGIME GATING]\n"
            "                                              |\n"
            "        +---------------------------------+---+-------------------------------------+\n"
            "        |                                 |                                         |\n"
            "        v                                 v                                         v\n"
            "  [Y < 0.85: WEBSTER]            [0.85 <= Y < 0.95: NEAR CAPACITY]       [Y >= 0.95: OVERSATURATED]\n"
            "  C_0 = (1.5*L + 5)/(1 - Y)      Stretched cycle (bounded by C_max)      C = C_max\n"
            f"  C = clamp(C_0, {min_c}, {max_c}) s       Splits equalise degree of saturation    Bottleneck phase prioritised;\n"
            "  g_i = (y_i / Y) * (C - L)                                               others metered (anti-spillback)\n"
            f"  Green clamps: g_min = {min_g} s, g_max = {max_g} s\n"
            "                                              |\n"
            "                                              v\n"
            "  [WEBSTER (1958) DELAY EVALUATION (src/decision/delay.py)]\n"
            "  lambda = g_i / C,  x_i = q_i / (lambda * s_i)\n"
            "      d_i = C*(1 - lambda)^2 / (2*(1 - lambda*x_i))  +  x_i^2 / (2*q_i*(1 - x_i))  - correction term\n"
            "  Aggregate Weighted Delay: d_avg = (sum_i d_i * q_i) / (sum_i q_i)\n"
            "+---------------------------------------------------------------------------------------------------+"
        )
        story.append(Preformatted(webster_flowchart, self.styles["CodeBlock"]))

        story.append(Paragraph("<b>Code Placement:</b> <code>src/decision/webster.py</code>, <code>src/decision/dual_regime.py</code> &amp; <code>src/decision/delay.py</code> · Functions: <code>webster_cycle()</code>, <code>webster_greens()</code>, <code>DualRegimeOptimizer.optimize()</code>, <code>webster_delay()</code>", self.styles["AcademicAnnotation"]))
        story.append(Paragraph("<b>Note:</b> The delay values shown in Studio 02 are Webster-model estimates computed from the analysed clip's counts. They are analytical predictions, not field measurements.", self.styles["AcademicBody"]))
        story.append(Spacer(1, 6))

        # --- 3.5 NEMA TS 2 Dual-Ring Barrier State Machine ---
        story.append(Paragraph("3.5 NEMA TS 2 Dual-Ring 8-Phase Barrier State Machine & Emergency Preemption", self.styles["AcademicH2"]))
        p_nema = (
            "<b>Physical Problem:</b> Signal phases cannot be switched arbitrarily: conflicting movements must never receive green "
            "together, and every change needs a yellow and all-red clearance.<br/>"
            "<b>Solution &amp; Algorithm:</b> OptiFlow implements a NEMA TS 2 style dual-ring 8-phase state machine in software. "
            "Ring 1 governs Phases 1 through 4 and Ring 2 governs Phases 5 through 8, separated by barrier synchronisation."
        )
        story.append(Paragraph(p_nema, self.styles["AcademicBody"]))

        nema_flowchart = (
            "+---------------------------------------------------------------------------------------------------+\n"
            "|               NEMA TS 2 DUAL-RING BARRIER CONCURRENT STATE MACHINE                                |\n"
            "+---------------------------------------------------------------------------------------------------+\n"
            "             STAGE 1: MAJOR ARTERIAL (N-S)          |        STAGE 2: MINOR CROSS STREET (E-W)\n"
            "   +------------------------------------------------+-----------------------------------------------+\n"
            "   | RING 1: [Phase 1: SB Left] --> [Phase 2: NB Thru] || [Phase 3: WB Left] --> [Phase 4: EB Thru] |\n"
            "   | BARRIER ====================================== BARRIER ======================================= |\n"
            "   | RING 2: [Phase 5: NB Left] --> [Phase 6: SB Thru] || [Phase 7: EB Left] --> [Phase 8: WB Thru] |\n"
            "   +------------------------------------------------+-----------------------------------------------+\n"
            "                                              |\n"
            "                                              v\n"
            "  [PHASE TIMING (default_timing_configs)]\n"
            "  1. MINIMUM GREEN: 7.0 s (through) / 5.0 s (protected left).\n"
            "  2. GAP-OUT: passage headway > vehicle_extension_s (2.5 s) after min green, with a conflicting call.\n"
            "  3. MAXIMUM GREEN: 60 s (P2/P6), 45 s (P4/P8), 25 s / 20 s (lefts).\n"
            f"  4. YELLOW (ITE): Y = t_r + v / (2a + 2gG) = {y_s} s through, {ly_s} s left.\n"
            f"  5. ALL-RED (ITE): R = (W + L) / v = {ar_s} s through, {lar_s} s left.\n"
            "                                              |\n"
            "                                              v\n"
            "  [CONCURRENT BARRIER SYNCHRONIZATION LOCK]\n"
            "  Neither Ring 1 nor Ring 2 is permitted to cross the barrier line into the next stage until BOTH rings\n"
            "  have completed their respective All-Red clearance intervals. If Ring 1 finishes first,\n"
            "  it enters a RED_HOLD state until Ring 2 finishes.\n"
            "                                              |\n"
            "                                              v\n"
            "  [EMERGENCY VEHICLE PREEMPTION]\n"
            "  Preemption call on target phase p_em (e.g. Phase 4 EB) with its compatible partner phase:\n"
            "    Step 1: End active conflicting greens early.\n"
            "    Step 2: Run each phase's configured yellow and all-red (yellow never below 3 s).\n"
            "    Step 3: Serve p_em and its partner, holding other approaches at red.\n"
            "+---------------------------------------------------------------------------------------------------+"
        )
        story.append(Preformatted(nema_flowchart, self.styles["CodeBlock"]))

        story.append(Paragraph("<b>Code Placement:</b> <code>src/decision/nema_dual_ring.py</code> · Classes: <code>NEMADualRingController</code>, <code>PhaseTimingConfig</code>, <code>PhaseInterval</code>; clearance formulas in <code>src/decision/clearance.py</code>", self.styles["AcademicAnnotation"]))
        story.append(Spacer(1, 6))

        # --- 3.6 Robertson Platoon Dispersion & Green Wave ---
        story.append(Paragraph("3.6 Multi-Junction Arterial Coordination & Robertson Platoon Dispersion", self.styles["AcademicH2"]))
        p_cor = (
            "<b>Physical Problem:</b> Timing intersections in isolation lets a platoon released by an upstream green arrive "
            "downstream on red, causing repeated stops.<br/>"
            "<b>Solution &amp; Algorithm:</b> OptiFlow coordinates a three-junction arterial with a common cycle and green-wave "
            "offsets, uses Robertson's platoon dispersion model to predict downstream arrival profiles and progression bandwidth, "
            "and offers a queue-clearance offset adjustment in the studio."
        )
        story.append(Paragraph(p_cor, self.styles["AcademicBody"]))

        corridor_flowchart = (
            "+---------------------------------------------------------------------------------------------------+\n"
            "|               ROBERTSON PLATOON DISPERSION & GREEN WAVE COORDINATION                              |\n"
            "+---------------------------------------------------------------------------------------------------+\n"
            "  Upstream Junction J_{j-1} discharges vehicle platoon: q_1(t)\n"
            "  Arterial Link: Distance d_{j-1, j} (metres), Progression Speed v_p (default 45 km/h = 12.5 m/s)\n"
            "  Cruise Travel Time: T = d_{j-1, j} / v_p  (seconds)\n"
            "                                              |\n"
            "                                              v\n"
            "  [ROBERTSON'S PLATOON DISPERSION RECURRENCE]\n"
            "      q_2(t) = F * q_1(t - beta*T) + (1.0 - F) * q_2(t - 1)\n"
            "      F = 1.0 / ( 1.0 + alpha * beta * T ),   alpha = 0.35, beta = 0.80\n"
            "                                              |\n"
            "                                              v\n"
            "  [GREEN-WAVE OFFSETS]\n"
            "      theta_j = (cumulative d_j / v_p) mod C_common\n"
            f"      SUMO corridor: C_common = {cor['cycle_s']:.0f} s, offsets {cor_off}\n"
            "                                              |\n"
            "                                              v\n"
            "  [QUEUE-CLEARANCE OFFSET ADJUSTMENT (studio feature)]\n"
            "      t_queue = (Q_j / 5.0 m) * 1.9 s, capped at 18 s;   theta_j* = theta_j - t_queue\n"
            "                                              |\n"
            "                                              v\n"
            "  Progression bandwidth and arrivals-on-green: progression_bandwidth_s(), predicted_arrivals_on_green_pct()\n"
            f"  Measured in SUMO (design v/c {cor['design_v_over_c']:.2f}, {cor_seeds} paired seeds, vs simultaneous offsets):\n"
            f"      Progressed direction: travel time {cor_tt}, stops {cor_stops}\n"
            f"      Opposite direction:   travel time {cor_opp}\n"
            f"      Oversaturated (v/c {cor['oversaturated_v_over_c']:.2f}): travel time {cor_over}\n"
            "+---------------------------------------------------------------------------------------------------+"
        )
        story.append(Preformatted(corridor_flowchart, self.styles["CodeBlock"]))

        story.append(Paragraph("<b>Code Placement:</b> <code>src/decision/corridor_coordinator.py</code> · Classes: <code>CorridorCoordinator</code> &amp; <code>RobertsonPlatoonParams</code>; SUMO network in <code>src/sumo/corridor_network.py</code>", self.styles["AcademicAnnotation"]))
        story.append(Paragraph("<b>Note:</b> The SUMO experiment uses the fixed green-wave offsets above. The queue-clearance adjustment is an interactive studio feature and is not part of the measured SUMO comparison.", self.styles["AcademicBody"]))
        story.append(Spacer(1, 10))

        # ======================================================================
        # 5. SECTION 4: STEP-BY-STEP LIVE DEMO PLAYBOOK (CLICK-BY-CLICK GUIDE)
        # ======================================================================
        story.append(Paragraph("4. Step-by-Step Live Demo Presentation Playbook", self.styles["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=6))

        p_play = (
            "This section provides a minute-by-minute presentation playbook for demonstrating OptiFlow live on screen. "
            "It is structured into explicit actions (what to click) and suggested speech (what to say to the examiner)."
        )
        story.append(Paragraph(p_play, self.styles["AcademicBody"]))

        # Playbook Step 1
        story.append(Paragraph("Step 1: The Home Operations Deck (0:00 - 1:30)", self.styles["AcademicH2"]))
        story.append(Paragraph("<b>Action on Screen:</b> Launch <code>streamlit run app/streamlit_app.py</code> and display the Home page at <code>http://localhost:8501</code>. Scroll down to the embedded browser-side intersection simulator.", self.styles["ScriptAction"]))
        speech_1 = (
            "\"Conventional fixed-time signals run the same timings regardless of demand. "
            "Simply counting vehicles with a detector is not enough to time a signal well. "
            "OptiFlow chains perception, ground-plane mapping, PCU demand, Webster-based timing, a dual-ring phase controller "
            "and corridor coordination, and we evaluated the control parts in SUMO. "
            "The simulator on this home page is an illustrative browser animation of the control concepts; "
            "the measured results come from the SUMO experiments I will show in the studios.\""
        )
        story.append(Paragraph(speech_1, self.styles["ScriptSpeech"]))

        # Playbook Step 2
        story.append(Paragraph("Step 2: Studio 01 · Video Analysis & Ground-Plane Mapping (1:30 - 3:30)", self.styles["AcademicH2"]))
        story.append(Paragraph("<b>Action on Screen:</b> Click on <b>'01 · Video Analysis'</b> in the sidebar. Choose a clip from <b>'Sample Clip Archive'</b> and click <b>'Execute Video Analysis &amp; Generate Plan'</b>. Point out the KPI tiles (Total Vehicles, PCU Demand Load, Max Queue Backlog, Wasted Green Saved), the annotated video with track IDs and speed vectors, and the <b>'Spatial Queue &amp; Backlog'</b> tab.", self.styles["ScriptAction"]))
        speech_2 = (
            f"\"YOLOv8n, fine-tuned on {n_cls} vehicle classes, detects the vehicles and ByteTrack assigns persistent IDs. "
            "Each track's position is mapped to the ground plane with a four-point homography computed by OpenCV's getPerspectiveTransform. "
            "The calibration panel takes four road points forming a measured rectangle and overlays 5 m distance lines so the fit can be checked by eye; without it a heuristic default is used. "
            "A 4-state constant-velocity Kalman filter in src/analysis/kalman.py smooths the ground positions and gives each vehicle a speed, "
            "which separates halted vehicles, below 5 km/h, from flowing ones. That split drives the halted-queue PCU and the queue backlog in metres.\""
        )
        story.append(Paragraph(speech_2, self.styles["ScriptSpeech"]))

        # Playbook Step 3
        story.append(Paragraph("Step 3: Studio 02 · Webster Optimization & Municipal PDF Audit (3:30 - 5:00)", self.styles["AcademicH2"]))
        story.append(Paragraph("<b>Action on Screen:</b> Navigate to <b>'02 · Signal Plan'</b> (or click <b>'Load Benchmark Intersection Plan (Demo)'</b> if no clip was analysed). Show the KPI tiles (Critical Flow Ratio Y, Optimized Cycle, Fixed Baseline Delay, Adaptive Delay). Switch to the <b>'Delay Comparison Chart'</b> tab and point out the Webster delay-vs-cycle curve d(C). Then, in <b>'Green Allocation Table'</b>, click <b>'Municipal Audit Report (PDF)'</b>.", self.styles["ScriptAction"]))
        speech_3 = (
            "\"Studio 02 turns PCU demand into signal timing. The tiles show the critical flow ratio Y for the analysed clip and the regime it falls in; "
            f"below 0.85 we use Webster's optimum cycle, clamped to {min_c} to {max_c} seconds, with greens proportional to the flow ratios. "
            "The fixed and adaptive delay tiles are Webster 1958 model estimates for this clip, not field measurements, so I read them off the screen rather than quoting a fixed figure. "
            "The d(C) curve shows the trade-off: short cycles waste a larger share of time as lost time, long cycles make vehicles wait longer at red. "
            "The audit button generates a PDF with the plan, the splits and a data-provenance section; any input that was not supplied is printed as 'not supplied' rather than filled with a default.\""
        )
        story.append(Paragraph(speech_3, self.styles["ScriptSpeech"]))

        # Playbook Step 4
        story.append(Paragraph("Step 4: Studio 03 · Model Validation & PCU Ablation (5:00 - 6:30)", self.styles["AcademicH2"]))
        story.append(Paragraph("<b>Action on Screen:</b> Navigate to <b>'03 · Model &amp; Metrics'</b>. Show the mAP@0.5 KPI tile and the 'Detector Accuracy (YOLOv8n)' table, then open the <b>'Count Accuracy'</b> and <b>'PCU Weighting Ablation'</b> tabs. Optionally show <b>'Training Curves'</b>.", self.styles["ScriptAction"]))
        speech_4 = (
            f"\"On the held-out test split of {cnt['images']} images, the fine-tuned {n_cls}-class YOLOv8n reaches mAP@0.5 of {det_7} and mAP@0.5:0.95 of {det_7_95}. "
            f"For a fair comparison with stock COCO weights we use only the {n_fair} classes both models share ({fair_classes}): "
            f"COCO YOLOv8n scores {det_coco4} and our fine-tuned model {det_ft4}, a gain of {det_delta4}. "
            "The headline tile compares our 7-class score with the 4-class COCO score, so I quote the like-for-like 4-class numbers. "
            f"For counting, the mean absolute error is {cnt['mae']:.3f} vehicles per image, R-squared {cnt['r2']:.3f}, and {cnt['exact_match_pct']:.1f}% of images are counted exactly. "
            "The PCU ablation tab shows that PCU weighting changes the Webster green split. Whether that helps was tested in SUMO: "
            f"with literature PCU factors the plan gave {lit_txt}; with SUMO-calibrated factors it gave {cal_txt}. "
            "So PCU weighting is only useful once the factors are calibrated.\""
        )
        story.append(Paragraph(speech_4, self.styles["ScriptSpeech"]))

        # Playbook Step 5
        story.append(Paragraph("Step 5: Studio 04 · RL Signal Control Benchmarks (6:30 - 7:30)", self.styles["AcademicH2"]))
        story.append(Paragraph("<b>Action on Screen:</b> Navigate to <b>'04 · RL Signal Control'</b> and open the <b>'Empirical Benchmarks'</b> tab. Show the normal and stress demand tables and the KPI tiles comparing each controller with Fixed-Time.", self.styles["ScriptAction"]))
        speech_5 = (
            f"\"We trained a PPO agent in a SUMO single-intersection environment and compared it with Fixed-Time and a rule-based actuated controller over {rl_n} paired seeds. "
            f"Delay is measured as {rl_metric}, so a controller cannot look better by keeping vehicles out of the network. "
            "The results on this tab come from rl_comparison.json and are reported as measured:\""
        )
        story.append(Paragraph(speech_5, self.styles["ScriptSpeech"]))
        story.append(Paragraph(rl_bullets, self.styles["ScriptSpeech"]))

        # Playbook Step 6
        story.append(Paragraph("Step 6: Studio 05 · NEMA TS 2 Dual-Ring & Emergency Preemption (7:30 - 9:00)", self.styles["AcademicH2"]))
        story.append(Paragraph("<b>Action on Screen:</b> Navigate to <b>'05 · NEMA TS 2 Dual-Ring'</b>. In <b>'Dual-Ring Visualizer &amp; Actuator'</b>, click <b>'Step (1.0s)'</b> three times. Show how Ring 1 and Ring 2 advance concurrently and point out the <b>'Barrier Synchronization'</b> tile ('Holding at Barrier' vs 'Concurrent Flow'). Then switch to <b>'Demand Simulator &amp; Preemption'</b>, select <code>Phase 4: Eastbound Arterial Through</code>, and click <b>'Dispatch Preemption Clearance'</b>.", self.styles["ScriptAction"]))
        speech_6 = (
            "\"Phase decisions pass through this NEMA TS 2 style dual-ring state machine. "
            "Ring 1 and Ring 2 run in parallel, and neither ring may cross the barrier into the next stage until both have completed their yellow and all-red intervals. "
            f"Clearance times come from the ITE formulas: {y_s} s yellow and {ar_s} s all-red for through movements. "
            "When I dispatch preemption on Phase 4, the emergency banner appears, conflicting phases are taken through their configured yellow and all-red, "
            "and Phase 4 with its compatible partner is served. The safety rules are enforced by the state machine logic in software.\""
        )
        story.append(Paragraph(speech_6, self.styles["ScriptSpeech"]))

        # Playbook Step 7
        story.append(Paragraph("Step 7: Studio 07 · Arterial Green-Wave Coordination (9:00 - 10:30)", self.styles["AcademicH2"]))
        story.append(Paragraph("<b>Action on Screen:</b> Navigate to <b>'07 · Arterial Corridor Coordination'</b>. Show the KPI row (Common Cycle, Progression Speed, Bandwidth Efficiency, Arrivals on Green, Stops Reduction (SUMO), Travel Time Reduction (SUMO)). Point out the green band in the <b>'Time-Space Diagram &amp; Green Wave'</b> tab, adjust the <b>'Spacing J1 -&gt; J2'</b> slider or click <b>'+5s'</b>, then open <b>'Arterial Performance Audit'</b> and switch the demand regime.", self.styles["ScriptAction"]))
        speech_7 = (
            "\"Studio 07 coordinates a three-junction arterial. Robertson's platoon dispersion model predicts how a platoon spreads out between junctions, "
            "which gives the bandwidth and arrivals-on-green tiles. The green band in the time-space diagram is the progression window at the design speed. "
            "The two SUMO tiles are measured, not predicted: in SUMO, with "
            f"a {cor['cycle_s']:.0f}-second common cycle and offsets {cor_off}, at design demand (v/c {cor['design_v_over_c']:.2f}) "
            f"the green wave changed southbound travel time by {cor_tt} and stops by {cor_stops} relative to simultaneous offsets, over {cor_seeds} paired seeds. "
            f"The opposite direction's travel time changed by {cor_opp}, but it can stop more than with random offsets, which is the usual two-way progression trade-off. "
            f"Under oversaturation (v/c {cor['oversaturated_v_over_c']:.2f}) the travel-time change is {cor_over}, because standing queues dominate. "
            "The queue sliders show the queue-clearance offset adjustment, an interactive feature that was not part of the SUMO comparison. "
            "This concludes the practical walkthrough of OptiFlow ITS.\""
        )
        story.append(Paragraph(speech_7, self.styles["ScriptSpeech"]))
        story.append(Spacer(1, 10))

        # ======================================================================
        # 6. SECTION 5: THE MASTER VIVA DEFENSE MATRIX (CONFRONTATIONAL Q&A)
        # ======================================================================
        story.append(Paragraph("5. The Master Viva Defense Matrix (Confrontational Viva Q&As)", self.styles["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=6))

        p_viva = (
            "When defending before senior examiners, answers should be concise, grounded in the code, and honest about limits. "
            "Below are twelve likely viva questions with suggested answers."
        )
        story.append(Paragraph(p_viva, self.styles["AcademicBody"]))

        viva_qas = [
            (
                "Q1: 'Isn't this project just a simple vehicle counter running YOLO and timer rules?'",
                "<b>Defense:</b> No. Counting is only the first stage. "
                "First, track positions are mapped to the ground plane with a four-point homography (cv2.getPerspectiveTransform, src/analysis/ipm.py). "
                "Second, a 4-state constant-velocity Kalman filter estimates speed in km/h and separates halted from flowing vehicles (src/analysis/kalman.py, src/analysis/kinematics.py). "
                "Third, demand is converted to PCUs. "
                "Fourth, signal timing comes from a three-regime Webster optimiser with Webster's delay model (src/decision/dual_regime.py, src/decision/delay.py). "
                "Fifth, phases are run by a NEMA TS 2 style dual-ring barrier state machine with ITE clearance intervals, and corridor offsets are evaluated in SUMO."
            ),
            (
                "Q2: 'Why did you use YOLOv8 instead of YOLOv10, YOLOv11, or RT-DETR?'",
                "<b>Defense:</b> YOLOv8n is small, well documented, and the Ultralytics package ships with ByteTrack tracking built in "
                "(tracker='bytetrack.yaml'), which our pipeline uses directly. That let us spend the project time on fine-tuning and on the control side. "
                "We did not benchmark the newer architectures, so we do not claim YOLOv8 is faster or more accurate than them. "
                f"What we did measure: the fine-tuned model reaches mAP@0.5 {det_7} over {n_cls} classes on the held-out test split, "
                f"and on the {n_fair} classes shared with COCO it improves from {det_coco4} to {det_ft4} ({det_delta4})."
            ),
            (
                "Q3: 'How do you calculate metric vehicle speed from a single 2D camera without LiDAR or stereo vision?'",
                "<b>Defense:</b> We assume vehicles move on the road plane and map pixel coordinates (u, v) to ground coordinates (X, Y) in metres with a planar homography H (src/analysis/ipm.py). "
                "H is computed from four point pairs by OpenCV's getPerspectiveTransform. "
                "A 4-state constant-velocity Kalman filter then tracks each vehicle's ground position over timestamped frames and gives velocity, so v = sqrt(Vx^2 + Vy^2). "
                "The accuracy in metres depends on the four ground points: without a surveyed calibration in Studio 01's panel, absolute speeds are approximate. "
                "A unit test checks that a constant-speed vehicle reads the same speed near and far from the camera."
            ),
            (
                "Q4: 'What happens if a camera fails, is occluded, or the video stream drops?'",
                "<b>Defense:</b> A software watchdog (src/decision/fail_safe.py, NEMAFailSafeWatchdog) monitors frame heartbeats and image quality. "
                "If no frame arrives for more than 2.0 seconds, or a frame has very low pixel variance (covered lens or black screen), or the frame is corrupt, "
                "it switches to FAILSAFE_ACTIVE and runs a pre-timed fixed-cycle fallback, still using full yellow and all-red clearance. "
                "It returns to normal operation only after the stream has been healthy for a recovery window. "
                "This is a software fallback; we have not built or tested hardware conflict-monitor integration."
            ),
            (
                "Q5: 'Why not allow Deep Reinforcement Learning (PPO) to directly control physical traffic lights?'",
                "<b>Defense:</b> Two reasons. Safety: a learned policy should not bypass minimum green, clearance intervals and conflict rules, so any policy would have to act through the dual-ring state machine. "
                "Evidence: our own SUMO benchmark does not justify it. "
                f"With {rl_n} paired seeds and delay measured as {rl_metric}:<br/>{rl_bullets}"
            ),
            (
                "Q6: 'What is Gap-Out and why is it better than fixed-time signal control?'",
                "<b>Defense:</b> Fixed-time signals give a phase the same green whether or not vehicles are present. "
                f"Our actuator (src/decision/actuator.py) holds a minimum green of {min_g} s, then ends the phase early (gap-out) if the gap between arriving vehicles exceeds 3.0 s. "
                f"The rule order is min-green, rest-in-green, max-out, dilemma-zone extension, gap-out; max-out is checked before the dilemma-zone extension, so an extension can never push green past the {max_g} s maximum. "
                "Studio 01's 'Wasted Green Saved' tile reports the green time saved for the analysed clip. Whether actuation beats Fixed-Time in our SUMO benchmark is reported, as measured, in Q5."
            ),
            (
                "Q7: 'How does your corridor coordination handle standing queues at downstream junctions?'",
                "<b>Defense:</b> A plain green wave assumes the downstream approach is empty. If a queue has built up, the arriving platoon has to stop behind it. "
                "The corridor studio offers a queue-clearance adjustment (CorridorCoordinator.compute_queue_clearance_adjustment): "
                "the queue length in metres is converted to vehicles at 5 m each, multiplied by a 1.9 s saturation headway, capped at 18 s, and the junction's offset is advanced by that amount. "
                "This is an interactive feature; our SUMO corridor results use the fixed green-wave offsets and do not include it."
            ),
            (
                "Q8: 'Why did you use Robertson's Platoon Dispersion instead of simple distance-over-speed travel time?'",
                "<b>Defense:</b> Vehicles do not travel as a rigid block: faster drivers pull ahead and slower ones lag, so a platoon spreads out with distance. "
                "Assuming a rigid platoon overestimates how many vehicles arrive inside the green window. "
                "Robertson's recurrence q_2(t) = F*q_1(t - beta*T) + (1-F)*q_2(t-1), with F = 1/(1 + alpha*beta*T), alpha = 0.35 and beta = 0.8, "
                "predicts the spread arrival profile, from which the code computes progression bandwidth and predicted arrivals on green. "
                "The offsets themselves use the travel time d/v at the progression speed."
            ),
            (
                "Q9: 'How did you validate that your system actually works and doesn't overfit?'",
                "<b>Defense:</b> Each part was evaluated separately: "
                f"(1) Detection on a held-out test split of {cnt['images']} images: mAP@0.5 {det_7} over {n_cls} classes; on the {n_fair} shared classes COCO {det_coco4} vs fine-tuned {det_ft4}. "
                f"(2) Counting on the same images: MAE {cnt['mae']:.3f} vehicles/image, RMSE {cnt['rmse']:.3f}, R-squared {cnt['r2']:.3f}, Pearson r {cnt['pearson_r']:.3f}, exact count {cnt['exact_match_pct']:.1f}%. "
                f"(3) PCU in SUMO: literature factors gave {lit_txt}; calibrated factors gave {cal_txt}. "
                f"(4) Corridor in SUMO, {cor_seeds} paired seeds with 95% confidence intervals: travel time {cor_tt} and stops {cor_stops} in the progressed direction at design demand. "
                f"(5) Reinforcement learning in SUMO, {rl_n} paired seeds: see Q5. "
                "Studio 02's delay numbers are Webster-model estimates, not part of this validation."
            ),
            (
                "Q10: 'What is the Dilemma Zone and how does OptiFlow handle phase transitions?'",
                "<b>Defense:</b> The dilemma zone is the stretch upstream of the stop line where a driver seeing yellow can neither stop comfortably nor clear the intersection before red. "
                "OptiFlow sizes clearance with the ITE formulas in src/decision/clearance.py: yellow Y = t_r + v / (2a + 2gG) and all-red R = (W + L) / v. "
                f"At 50 km/h this gives {y_s} s yellow; for a 20 m crossing it gives {ar_s} s all-red (left turns: {ly_s} s / {lar_s} s). "
                "These values are used by the dual-ring controller, actuator, fail-safe, preemption and live policy, and preemption never shortens yellow below 3 s. "
                "The actuator also extends green for vehicles in the dilemma zone, but never past maximum green."
            ),
            (
                "Q11: 'Why does your system use Passenger Car Units (PCU) instead of raw vehicle counts?'",
                "<b>Defense:</b> Raw counts treat a bus and a motorcycle as the same demand. PCUs weight each class by how much capacity it uses. "
                f"Our default factors are literature values ({lit_pcu_txt}), marked NOT VERIFIED in src/config.py. "
                f"We tested them in SUMO: calibrating discharge headways gives effective PCUs of {eff_txt}, quite different from the literature values. "
                f"A Webster plan using the literature factors gave {lit_txt}; one using the calibrated factors gave {cal_txt}. "
                "So our honest conclusion is that PCU weighting helps only when the factors are calibrated to local discharge behaviour."
            ),
            (
                "Q12: 'Can this software integrate with real traffic signal controllers?'",
                "<b>Defense:</b> Not yet in the field. src/hardware/controller_bridge.py can send the controller state over a USB serial port "
                "(for example to an Arduino, ESP32 or Raspberry Pi LED fixture), broadcast it over UDP to digital twins and dashboards, or run a virtual emulator for testing. "
                "Connecting to a real cabinet controller would need the controller vendor's interface and a conflict monitor, which are outside the scope of this project."
            ),
        ]

        for q_title, q_ans in viva_qas:
            story.append(Paragraph(f"<b>{q_title}</b>", self.styles["AcademicH3"]))
            story.append(Paragraph(q_ans, self.styles["AcademicBody"]))
            story.append(Spacer(1, 3))

        story.append(Spacer(1, 10))

        # ======================================================================
        # 7. SECTION 6: COMPLETE CODEBASE REPOSITORY MAP
        # ======================================================================
        story.append(Paragraph("6. Codebase Repository Map & Navigation Tree", self.styles["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=6))

        p_tree = (
            "To facilitate rapid file discovery during a technical evaluation, the main parts of the OptiFlow ITS codebase "
            "are outlined below."
        )
        story.append(Paragraph(p_tree, self.styles["AcademicBody"]))

        code_tree = (
            "OptiFlow-ITS/\n"
            "├── app/                                  # Streamlit Multi-Page Operator Console\n"
            "│   ├── streamlit_app.py                  # Home Page & Embedded Browser Simulator\n"
            "│   ├── components/                       # Shared UI Components\n"
            "│   │   ├── charts.py                     # Altair Charts, Delay Comparison & Webster Curve d(C)\n"
            "│   │   ├── roi_editor.py                 # Approach ROI Polygons\n"
            "│   │   ├── state.py                      # Cached Session State Management\n"
            "│   │   ├── video.py                      # Clip Analysis Helpers\n"
            "│   │   └── theme.py                      # UI Styling\n"
            "│   └── pages/                            # Engineering Studios\n"
            "│       ├── 1_Intersection_Analysis.py    # Studio 01: Video Inference, Queues & Signal Plan\n"
            "│       ├── 2_Signal_Plan.py              # Studio 02: Webster Optimization & Municipal Audit PDF\n"
            "│       ├── 3_Model_and_Metrics.py        # Studio 03: Detector mAP, Count Accuracy & PCU Ablation\n"
            "│       ├── 4_RL_Signal_Control.py        # Studio 04: PPO / SUMO Twin & Paired-Seed Benchmarks\n"
            "│       ├── 5_NEMA_8Phase_Studio.py       # Studio 05: NEMA TS 2 Dual-Ring & Preemption Dispatch\n"
            "│       ├── 6_Live_CCTV_Studio.py         # Studio 06: Live CCTV / RTSP Ingestion\n"
            "│       └── 7_Corridor_Coordination.py    # Studio 07: Green Wave, TSD & SUMO Corridor Results\n"
            "├── src/                                  # Core Algorithmic Engines\n"
            "│   ├── analysis/                         # Perception, Spatial & Kinematic Engines\n"
            "│   │   ├── ipm.py                        # 4-Point Homography (cv2.getPerspectiveTransform)\n"
            "│   │   ├── ipm_calibration.py            # Per-Approach IPM Configurations\n"
            "│   │   ├── kalman.py                     # 4-State Constant-Velocity Kalman Filter\n"
            "│   │   ├── kinematics.py                 # Halted / Creeping / Flowing Classification\n"
            "│   │   ├── pcu.py                        # PCU Transformation\n"
            "│   │   ├── saturation.py                 # Discharge-Headway Saturation Flow Calibrator\n"
            "│   │   ├── queue.py                      # Congestion Index\n"
            "│   │   └── violations.py                 # Red-Light Violation Detection\n"
            "│   ├── decision/                         # Signal Control & Safety Logic\n"
            "│   │   ├── actuator.py                   # Gap-Out, Max-Out & Dilemma-Zone Actuator\n"
            "│   │   ├── clearance.py                  # ITE Yellow & All-Red Formulas\n"
            "│   │   ├── corridor_coordinator.py       # Robertson Dispersion, Offsets & Bandwidth\n"
            "│   │   ├── delay.py                      # Webster (1958) Delay Model\n"
            "│   │   ├── dual_regime.py                # Three-Regime Cycle Optimiser\n"
            "│   │   ├── fail_safe.py                  # Software Watchdog & Pre-Timed Fallback\n"
            "│   │   ├── nema_dual_ring.py             # NEMA TS 2 Dual-Ring 8-Phase State Machine\n"
            "│   │   └── webster.py                    # Webster Optimal Cycle C_0 & Green Splits\n"
            "│   ├── models/detector.py                # YOLOv8 Detector + ByteTrack Tracking\n"
            "│   ├── inference/analyze_video.py        # End-to-End Clip Processing Pipeline\n"
            "│   ├── hardware/controller_bridge.py     # Serial / UDP / Virtual Controller Bridge\n"
            "│   ├── reports/                          # PDF Report Generators\n"
            "│   │   ├── audit_report.py               # Municipal Audit PDF (with Data Provenance)\n"
            "│   │   ├── verified_results.py           # Single Source for Every Quoted Result\n"
            "│   │   └── generate_live_demo_walkthrough_pdf.py # This Walkthrough PDF\n"
            "│   ├── rl/                               # Reinforcement Learning\n"
            "│   │   ├── controllers.py                # Fixed-Time & Rule-Based Controllers\n"
            "│   │   ├── evaluate.py                   # Paired-Seed Controller Benchmark\n"
            "│   │   └── train.py                      # PPO Training\n"
            "│   └── sumo/                             # SUMO Simulation Bridge\n"
            "│       ├── corridor_network.py           # Three-Junction Arterial Network\n"
            "│       └── env.py                        # Gymnasium SUMO TraCI Environment\n"
            "└── tests/                                # Pytest Test Suite\n"
            "    ├── test_actuator.py                  # Gap-out, max-out and dilemma zone tests\n"
            "    ├── test_clearance.py                 # ITE yellow / all-red tests\n"
            "    ├── test_corridor_coordinator.py      # Robertson dispersion and offset tests\n"
            "    ├── test_ipm.py                       # Homography coordinate mapping tests\n"
            "    ├── test_kalman.py                    # Kalman filter and near/far speed tests\n"
            "    ├── test_kinematics.py                # Halted / flowing classification tests\n"
            "    └── test_nema_dual_ring.py            # Dual-ring barrier interlock tests"
        )
        story.append(Preformatted(code_tree, self.styles["CodeBlock"]))

        return story

    def generate(self) -> Path:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        story = self._build_story()
        self.doc.build(story, canvasmaker=NumberedCanvas)
        return self.output_path


def main() -> None:
    generator = LiveDemoWalkthroughPDFGenerator()
    pdf_path = generator.generate()
    print(f"Successfully generated: {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")

    # Copy to workspace root as requested ("names it livedemowalkthrough.pdf")
    root_pdf = config.ROOT / "livedemowalkthrough.pdf"
    shutil.copyfile(pdf_path, root_pdf)
    print(f"Copied to project root: {root_pdf}")

    # Copy to artifact directory if it exists
    artifact_dir = Path("C:/Users/Zbook/.gemini/antigravity/brain/02806e3b-9fe8-4b98-b7e3-60137a9eafb1")
    if artifact_dir.exists():
        art_pdf = artifact_dir / "livedemowalkthrough.pdf"
        shutil.copyfile(pdf_path, art_pdf)
        print(f"Copied to artifact directory: {art_pdf}")


if __name__ == "__main__":
    main()
