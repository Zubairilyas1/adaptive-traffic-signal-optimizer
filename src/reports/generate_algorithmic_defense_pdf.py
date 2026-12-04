"""OptiFlow ITS - Algorithmic Specification & Theoretical Defense Whitepaper PDF Generator.

Layout:
- Strictly Monochrome / Black & White palette (zero decorative color tints)
- Times New Roman typography hierarchy (16pt Title, 14pt H2, 13pt H3, 12pt Body)
- Mathematical formulations, code placement, and comparative trade-offs
- Examiner Defense Matrix (15 viva Q&As)
- Two-pass NumberedCanvas for 'Page X of Y' dynamic stamping

Content rules:
- Every experimental result is read at build time from
  reports/results_summary.json through src.reports.verified_results; no result
  number is typed into the prose.
- Design constants (Webster clamps, ITE clearance inputs, Kalman noise,
  Robertson parameters, watchdog thresholds) are read from the code that uses
  them, so the document describes what the code actually implements.
"""

from __future__ import annotations

import html
import inspect
from pathlib import Path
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
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src import config
from src.analysis import kinematics as kin
from src.analysis.kalman import ConstantVelocityKalman
from src.analysis.saturation import SaturationFlowCalibrator
from src.decision import clearance as clr_mod
from src.decision.actuator import AdaptiveActuator
from src.decision.corridor_coordinator import CorridorCoordinator, RobertsonPlatoonParams
from src.decision.dual_regime import DualRegimeOptimizer
from src.decision.fail_safe import NEMAFailSafeWatchdog
from src.decision.nema_dual_ring import NEMAPhase, default_timing_configs
from src.reports import verified_results as vr
from src.reports.fonts import register_unicode_fonts  # noqa: E402

register_unicode_fonts()  # Greek symbols (α, θ, σ) need TrueType fonts

from src.sumo.corridor_network import ArterialCorridorConfig

OUTPUT_DIR = config.ROOT / "reports"
OUTPUT_PDF_PATH = OUTPUT_DIR / "OptiFlow_Algorithmic_Defense_Whitepaper.pdf"


# ---------------------------------------------------------------------------
# Helpers that turn verified data into prose (no hardcoded results)
# ---------------------------------------------------------------------------
def _esc(text: str) -> str:
    return html.escape(text, quote=False)


def _ci_verdict(lo: float, hi: float, better: str, worse: str, same: str) -> str:
    """Verdict from a 95% CI of a reduction (positive = improvement)."""
    if lo > 0:
        return better
    if hi < 0:
        return worse
    return same


def _rl_controllers() -> List[str]:
    """Controllers present in the paired RL data, in first-seen order."""
    names: List[str] = []
    for ctrls in vr.rl_paired().values():
        for name in ctrls:
            if name not in names:
                names.append(name)
    return names


def _rl_results_html() -> str:
    """One bullet per (scenario, controller) pair, generated from the data."""
    lines = []
    for scenario, ctrls in vr.rl_paired().items():
        for name in ctrls:
            lines.append("&bull; " + _esc(vr.rl_sentence(name, scenario)))
    return "<br/>".join(lines)


def _rl_short(controller: str) -> str:
    """'lower delay under normal demand, higher delay under stress demand', from data."""
    parts = []
    for scenario, ctrls in vr.rl_paired().items():
        if controller not in ctrls:
            continue
        lo, hi = ctrls[controller]["ci95_abs"]
        verdict = _ci_verdict(lo, hi, "lower delay", "higher delay", "no significant difference in delay")
        parts.append(f"{verdict} than Fixed-Time under {scenario} demand")
    return "; ".join(parts) if parts else "no paired result in the current data"


def _n_seeds_rl() -> int:
    for ctrls in vr.rl_paired().values():
        for r in ctrls.values():
            return int(r["n_seeds"])
    return 0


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
            # Bottom notice only
            self.saveState()
            self.setFont("Times-Roman", 9)
            self.setFillColor(colors.HexColor("#333333"))
            self.drawString(54, 36, "OptiFlow ITS · Technical Whitepaper & Defense Specification (Academic Project)")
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
        self.drawString(54, 752, "OPTIFLOW ITS · COMPREHENSIVE ALGORITHMIC SPECIFICATION & DEFENSE WHITEPAPER")
        self.drawRightString(612 - 54, 752, "ACADEMIC PROJECT SPECIFICATION")
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 746, 612 - 54, 746)

        # Running Bottom Footer
        self.setFont("Times-Roman", 8.5)
        self.drawString(54, 36, "DEPARTMENT OF COMPUTER SCIENCE & ARTIFICIAL INTELLIGENCE · TRAFFIC SYSTEMS ENG.")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(612 - 54, 36, page_str)
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 48, 612 - 54, 48)

        self.restoreState()


class AlgorithmicDefenseReportBuilder:
    """Builds the comprehensive Black & White 12pt Times New Roman Algorithmic Defense Whitepaper."""

    def __init__(self, output_path: Optional[Path] = None) -> None:
        self.output_path = output_path or OUTPUT_PDF_PATH
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.styles = getSampleStyleSheet()
        self._init_academic_styles()

    def _init_academic_styles(self) -> None:
        """Enforces strictly black-and-white Times New Roman typography hierarchy."""
        # Document Title (16pt Times-Bold)
        self.styles.add(ParagraphStyle(
            name="AcademicTitle",
            fontName="Times-Bold",
            fontSize=16,
            leading=20,
            alignment=TA_CENTER,
            textColor=colors.black,
            spaceAfter=8,
        ))

        # Document Subtitle (12pt Times-Italic)
        self.styles.add(ParagraphStyle(
            name="AcademicSubtitle",
            fontName="Times-Italic",
            fontSize=12,
            leading=16,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#222222"),
            spaceAfter=14,
        ))

        # Metadata Header (10pt Times-Roman)
        self.styles.add(ParagraphStyle(
            name="AcademicMeta",
            fontName="Times-Roman",
            fontSize=10,
            leading=13,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#333333"),
            spaceAfter=18,
        ))

        # Primary Section Heading H1 (14pt Times-Bold)
        self.styles.add(ParagraphStyle(
            name="AcademicH1",
            fontName="Times-Bold",
            fontSize=14,
            leading=18,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=14,
            spaceAfter=6,
            keepWithNext=True,
        ))

        # Secondary Subsection Heading H2 (13pt Times-BoldItalic)
        self.styles.add(ParagraphStyle(
            name="AcademicH2",
            fontName="Times-BoldItalic",
            fontSize=13,
            leading=16.5,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=11,
            spaceAfter=5,
            keepWithNext=True,
        ))

        # Tertiary Subsection Heading H3 (12pt Times-Bold)
        self.styles.add(ParagraphStyle(
            name="AcademicH3",
            fontName="Times-Bold",
            fontSize=12,
            leading=15,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True,
        ))

        # Base Body Text (12pt Times-Roman, 15.6pt leading)
        self.styles.add(ParagraphStyle(
            name="AcademicBody",
            fontName="Times-Roman",
            fontSize=12,
            leading=15.6,
            alignment=TA_JUSTIFY,
            textColor=colors.black,
            spaceBefore=0,
            spaceAfter=6,
        ))

        # Bullet List Item (12pt Times-Roman)
        self.styles.add(ParagraphStyle(
            name="AcademicBullet",
            fontName="Times-Roman",
            fontSize=12,
            leading=15.6,
            alignment=TA_LEFT,
            leftIndent=18,
            firstLineIndent=-10,
            textColor=colors.black,
            spaceBefore=2,
            spaceAfter=4,
        ))

        # Equation Box (11pt Times-BoldItalic / Centered)
        self.styles.add(ParagraphStyle(
            name="AcademicEquation",
            fontName="Times-BoldItalic",
            fontSize=11.5,
            leading=15,
            alignment=TA_CENTER,
            textColor=colors.black,
            spaceBefore=4,
            spaceAfter=4,
        ))

        # Code / Parameter Annotation (10pt Times-Italic)
        self.styles.add(ParagraphStyle(
            name="AcademicAnnotation",
            fontName="Times-Italic",
            fontSize=10,
            leading=13,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#222222"),
            spaceBefore=2,
            spaceAfter=5,
        ))

        # Table Cell Normal (10pt Times-Roman)
        self.styles.add(ParagraphStyle(
            name="AcademicTableCell",
            fontName="Times-Roman",
            fontSize=10,
            leading=13,
            alignment=TA_LEFT,
            textColor=colors.black,
        ))

        # Table Cell Bold / Header (10.5pt Times-Bold)
        self.styles.add(ParagraphStyle(
            name="AcademicTableHead",
            fontName="Times-Bold",
            fontSize=10.5,
            leading=13.5,
            alignment=TA_LEFT,
            textColor=colors.black,
        ))

        # Defense Question Heading (12pt Times-BoldItalic)
        self.styles.add(ParagraphStyle(
            name="DefenseQ",
            fontName="Times-BoldItalic",
            fontSize=12,
            leading=15.5,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=10,
            spaceAfter=4,
            keepWithNext=True,
        ))

        # Defense Answer Text (12pt Times-Roman)
        self.styles.add(ParagraphStyle(
            name="DefenseA",
            fontName="Times-Roman",
            fontSize=12,
            leading=15.6,
            alignment=TA_JUSTIFY,
            leftIndent=12,
            textColor=colors.black,
            spaceBefore=2,
            spaceAfter=8,
        ))

    def build_pdf(self) -> Path:
        """Compile and build the complete whitepaper flowable story."""
        doc = SimpleDocTemplate(
            str(self.output_path),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54,
        )

        story: List[Any] = []
        usable_w = 504.0  # 612 - 108
        S = self.styles

        # ------------------------------------------------------------------
        # Verified results (read at build time) and design constants (read
        # from the code that uses them). Nothing below is typed by hand.
        # ------------------------------------------------------------------
        det = vr.detection()
        cnt = vr.counting()
        pcu_h = vr.pcu_headline()
        cor = vr.corridor_headline()
        clr = vr.clearance()
        rl_names = _rl_controllers()
        ppo_names = [n for n in rl_names if n.startswith("PPO")]
        rl_seeds = _n_seeds_rl()

        fair_cls = ", ".join(det["fair_classes"])
        n_cls = len(det["per_class"])
        cls_names = ", ".join(c["name"] for c in det["per_class"])

        lit_lo, lit_hi = pcu_h["literature_ci95_abs"]
        cal_lo, cal_hi = pcu_h["calibrated_ci95_abs"]
        lit_verdict = _ci_verdict(lit_lo, lit_hi, "significantly less delay", "significantly more delay",
                                  "no significant difference in delay")
        cal_verdict = _ci_verdict(cal_lo, cal_hi, "significantly less delay", "significantly more delay",
                                  "no significant difference in delay")
        eff_pcu = pcu_h["effective_pcu"]
        eff_pcu_txt = ", ".join(f"{k} {v:.2f}" for k, v in eff_pcu.items() if k != "car")
        sat_cal = pcu_h["saturation_flow_veh_h_lane"]
        pcu_lit_txt = ", ".join(f"{k} {v:g}" for k, v in config.PCU_FACTORS.items())

        offsets_txt = ", ".join(f"{j} {o:.0f} s" for j, o in cor["offsets_s"].items())
        tt_lo, tt_hi = cor["travel_time_ci95_abs"]
        st_lo, st_hi = cor["stops_ci95_abs"]

        kf = ConstantVelocityKalman()
        kf_sigma_a = kf.sigma_accel
        kf_sigma_z = float(kf.R[0, 0]) ** 0.5

        sat_cal_obj = SaturationFlowCalibrator()
        dro = DualRegimeOptimizer()
        r2_cycle = min(dro.max_cycle, max(dro.min_cycle, dro.min_cycle + (dro.max_cycle - dro.min_cycle) * 0.85))
        act_gap = inspect.signature(AdaptiveActuator.__init__).parameters["gap_threshold_s"].default
        nema_cfg = default_timing_configs()
        p2 = nema_cfg[NEMAPhase.P2_NB_THROUGH]
        p1 = nema_cfg[NEMAPhase.P1_SB_LEFT]
        wd = NEMAFailSafeWatchdog()
        rob = RobertsonPlatoonParams()
        ccfg = ArterialCorridorConfig()
        corridor_len = ccfg.d12_m + ccfg.d23_m
        arterial_green = inspect.signature(CorridorCoordinator.__init__).parameters["arterial_green_s"].default
        v_prog_mps = ccfg.progression_speed_kmh / 3.6
        link_F = [rob.smoothing_factor(d / v_prog_mps) for d in (ccfg.d12_m, ccfg.d23_m)]
        F_txt = " and ".join(f"{f:.2f}" for f in link_F)

        # ======================================================================
        # 1. TITLE & COVER HEADER BLOCK
        # ======================================================================
        story.append(Paragraph(
            "OPTIFLOW ITS: ALGORITHMIC SPECIFICATION AND THEORETICAL DEFENSE WHITEPAPER",
            S["AcademicTitle"],
        ))
        story.append(Paragraph(
            "Mathematical Formulations, Code Placement, Comparative Algorithm Justifications, "
            "and Examiner Defense Matrix for an Adaptive Traffic Signal Research Prototype",
            S["AcademicSubtitle"],
        ))
        story.append(Paragraph(
            "<b>Engineering Whitepaper &amp; Viva Defense Reference</b><br/>"
            "Department of Computer Science &amp; Artificial Intelligence · Traffic Systems &amp; Cyber-Physical Automation<br/>"
            "Publication Standard: 12pt Times New Roman · Monochromatic Academic Print Edition",
            S["AcademicMeta"],
        ))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.black, spaceBefore=4, spaceAfter=14))

        # ======================================================================
        # 2. ABSTRACT
        # ======================================================================
        story.append(Paragraph("<b>ABSTRACT</b>", S["AcademicH3"]))
        abstract_p = (
            "This document sets out the algorithmic specification, mathematical foundations and design rationale "
            "of the <b>OptiFlow Intelligent Transportation System (ITS)</b>, a university research prototype. "
            "A common assumption is that a computer-vision traffic project only runs a pretrained YOLO detector, "
            "counts boxes in a region and switches lights on a timer. This whitepaper shows what the code does beyond that. "
            "It describes sixteen algorithms in five tiers: (1) detection, tracking, ground-plane Kalman filtering and "
            "motion-state classification; (2) planar homography and saturation-flow / PCU handling; (3) Webster cycle "
            "optimisation, Webster delay and regime switching; (4) actuated gap-out / max-out control, ITE clearance "
            "intervals and a NEMA TS 2 style dual-ring controller; and (5) Proximal Policy Optimization (PPO) evaluated in "
            "SUMO, and Robertson platoon dispersion with green-wave offsets for a three-junction corridor. "
            "For each component we give its code location, compare it with alternatives, and state the measured results "
            "where an experiment exists. All result figures are read at build time from <i>reports/results_summary.json</i>. "
            "A fifteen-question viva defense matrix closes the document."
        )
        story.append(Paragraph(abstract_p, S["AcademicBody"]))
        story.append(Spacer(1, 10))

        # ======================================================================
        # 3. SECTION 1: PIPELINE & TAXONOMY
        # ======================================================================
        story.append(Paragraph("1. System Architecture & Algorithmic Information Pipeline", S["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=8))

        sec1_p1 = (
            "A traffic signal operates under constraints set by the Institute of Transportation Engineers (ITE), the "
            "Highway Capacity Manual (HCM), the MUTCD and the NEMA TS 2 controller standard. Raw pixel counts or unconstrained "
            "neural-network outputs do not respect those constraints, so OptiFlow arranges its algorithms as a sequential "
            "pipeline: perception produces tracks, tracks are projected to the ground plane, ground-plane motion separates "
            "standing queues from moving traffic, and the queue estimates feed deterministic timing and actuation logic. "
            "Reinforcement learning and corridor coordination are evaluated in the SUMO microsimulator."
        )
        story.append(Paragraph(sec1_p1, S["AcademicBody"]))

        arch_data = [
            [
                Paragraph("<b>Pipeline Stage</b>", S["AcademicTableHead"]),
                Paragraph("<b>Algorithms Executed</b>", S["AcademicTableHead"]),
                Paragraph("<b>Primary Source File</b>", S["AcademicTableHead"]),
                Paragraph("<b>Operational Output</b>", S["AcademicTableHead"]),
            ],
            [
                Paragraph("<b>Tier 1: Perception &amp; Kinematics</b>", S["AcademicTableCell"]),
                Paragraph(f"Fine-tuned YOLOv8n ({n_cls} classes), ByteTrack (Ultralytics), 4-state constant-velocity Kalman filter, motion-state classification", S["AcademicTableCell"]),
                Paragraph("<code>src/models/detector.py<br/>src/analysis/kalman.py<br/>src/analysis/kinematics.py</code>", S["AcademicTableCell"]),
                Paragraph("Tracks, ground-plane speeds, halted queue vs. flowing traffic", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>Tier 2: Metric Spatial Projection</b>", S["AcademicTableCell"]),
                Paragraph("4-point planar homography (cv2.getPerspectiveTransform), discharge-headway calibrator, PCU weighting", S["AcademicTableCell"]),
                Paragraph("<code>src/analysis/ipm.py<br/>src/analysis/saturation.py<br/>src/analysis/pcu.py</code>", S["AcademicTableCell"]),
                Paragraph("Ground coordinates and queue length (m), PCU demand", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>Tier 3: Optimization &amp; Delay</b>", S["AcademicTableCell"]),
                Paragraph("Webster cycle and green split, Webster (1958) delay model, three-regime optimiser", S["AcademicTableCell"]),
                Paragraph("<code>src/decision/webster.py<br/>src/decision/delay.py<br/>src/decision/dual_regime.py</code>", S["AcademicTableCell"]),
                Paragraph("Cycle length <i>C</i><sub>0</sub>, green times <i>g<sub>i</sub></i>, regime label", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>Tier 4: Actuation &amp; Safety</b>", S["AcademicTableCell"]),
                Paragraph("Actuated min-green / rest / max-out / dilemma extension / gap-out, ITE clearance, NEMA dual ring, watchdog", S["AcademicTableCell"]),
                Paragraph("<code>src/decision/actuator.py<br/>src/decision/clearance.py<br/>src/decision/nema_dual_ring.py</code>", S["AcademicTableCell"]),
                Paragraph("Signal aspect transitions (G/Y/R), barrier synchronisation, preemption", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>Tier 5: Network Coordination &amp; RL</b>", S["AcademicTableCell"]),
                Paragraph("Proximal Policy Optimization (PPO), Robertson platoon dispersion, green-wave offsets", S["AcademicTableCell"]),
                Paragraph("<code>src/rl/train.py<br/>src/decision/corridor_coordinator.py</code>", S["AcademicTableCell"]),
                Paragraph("Paired SUMO benchmarks, offsets <i>&theta;<sub>k</sub></i>, progression bandwidth", S["AcademicTableCell"]),
            ],
        ]

        arch_table = Table(arch_data, colWidths=[105, 145, 120, 134])
        arch_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#444444")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(arch_table)
        story.append(Spacer(1, 12))

        # ======================================================================
        # 4. SECTION 2: ALGORITHMS
        # ======================================================================
        story.append(Paragraph("2. Algorithmic Specifications & Mathematical Derivations", S["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=8))

        # ----------------------------------------------------------------------
        # 2.1 ByteTrack
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.1. ByteTrack Multi-Object Association Algorithm", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/models/detector.py</code>, <code>src/inference/analyze_video.py</code> · Ultralytics <code>tracker=\"bytetrack.yaml\"</code>", S["AcademicAnnotation"]))

        bt_desc = (
            "<b>Mathematical Formulation:</b> Unlike classical SORT, ByteTrack does not discard low-confidence boxes. "
            "In dense mixed traffic, a vehicle partly hidden behind a bus loses detector confidence; discarding it fragments the track. "
            "ByteTrack runs two rounds of Hungarian assignment. Let <i>D</i><sub>high</sub> be detections whose score is at or above a "
            "high threshold and <i>D</i><sub>low</sub> those between a low and the high threshold. Tracklets <i>T</i>, whose boxes are "
            "predicted forward by ByteTrack's own internal Kalman filter, are first matched to <i>D</i><sub>high</sub> using an IoU cost "
            "matrix <b>C</b><sub>1</sub>; tracklets left unmatched are then matched to <i>D</i><sub>low</sub> with cost matrix "
            "<b>C</b><sub>2</sub>. A tracklet is removed after it stays unmatched for longer than a track buffer. "
            "OptiFlow uses the threshold and buffer values of the Ultralytics default <i>bytetrack.yaml</i>; it does not re-implement or retune ByteTrack."
        )
        story.append(Paragraph(bt_desc, S["AcademicBody"]))

        bt_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. SORT:</i> SORT uses one matching stage with a single detection threshold, so partly occluded vehicles drop out "
            "of the track set and a standing queue can appear shorter than it is.<br/>"
            "• <i>vs. DeepSORT:</i> DeepSORT runs an additional appearance (Re-ID) network on every box. That adds compute per vehicle, "
            "and vehicles of the same model and colour look alike, which limits what appearance features add. ByteTrack associates on "
            "motion and IoU only and ships with Ultralytics. We did not benchmark tracking accuracy (e.g. MOTA) ourselves."
        )
        story.append(Paragraph(bt_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.2 Kalman filter (4-state, ground plane)
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.2. Four-State Constant-Velocity Kalman Filter (Ground Plane)", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/analysis/kalman.py</code> · Class: <code>ConstantVelocityKalman</code>, used by <code>VehicleKinematics</code> in <code>src/analysis/kinematics.py</code>", S["AcademicAnnotation"]))

        kf_desc = (
            "<b>Mathematical Formulation:</b> For speed estimation each tracked vehicle has its own filter with state "
            "<b>x</b> = [<i>X</i>, <i>Y</i>, <i>V<sub>x</sub></i>, <i>V<sub>y</sub></i>]<sup><i>T</i></sup>, where (<i>X</i>, <i>Y</i>) is the "
            "bottom-centre ground-contact point of the box projected to road coordinates in metres (Section 2.4), and "
            "(<i>V<sub>x</sub></i>, <i>V<sub>y</sub></i>) is the ground velocity in m/s. The measurement is position only, "
            "<b>H</b> = [[1,0,0,0],[0,1,0,0]], and the transition uses the actual frame interval <i>dt</i>:"
        )
        story.append(Paragraph(kf_desc, S["AcademicBody"]))
        story.append(Paragraph("<b>F</b>(<i>dt</i>) = [[1,0,<i>dt</i>,0],[0,1,0,<i>dt</i>],[0,0,1,0],[0,0,0,1]], &nbsp;&nbsp; <b>Q</b><sub>axis</sub> = &sigma;<sub>a</sub><sup>2</sup> [[<i>dt</i><sup>4</sup>/4, <i>dt</i><sup>3</sup>/2],[<i>dt</i><sup>3</sup>/2, <i>dt</i><sup>2</sup>]]", S["AcademicEquation"]))
        story.append(Paragraph("<b>x</b><sub><i>k</i>|<i>k</i>-1</sub> = <b>F</b> <b>x</b><sub><i>k</i>-1|<i>k</i>-1</sub>, &nbsp;&nbsp;&nbsp;&nbsp; <b>P</b><sub><i>k</i>|<i>k</i>-1</sub> = <b>F</b> <b>P</b><sub><i>k</i>-1|<i>k</i>-1</sub> <b>F</b><sup><i>T</i></sup> + <b>Q</b>", S["AcademicEquation"]))
        story.append(Paragraph("<b>K</b><sub><i>k</i></sub> = <b>P</b><sub><i>k</i>|<i>k</i>-1</sub> <b>H</b><sup><i>T</i></sup> (<b>H</b> <b>P</b><sub><i>k</i>|<i>k</i>-1</sub> <b>H</b><sup><i>T</i></sup> + <b>R</b>)<sup>-1</sup>, &nbsp;&nbsp;&nbsp;&nbsp; <b>x</b><sub><i>k</i>|<i>k</i></sub> = <b>x</b><sub><i>k</i>|<i>k</i>-1</sub> + <b>K</b><sub><i>k</i></sub>(<b>z</b><sub><i>k</i></sub> - <b>H</b> <b>x</b><sub><i>k</i>|<i>k</i>-1</sub>)", S["AcademicEquation"]))
        story.append(Paragraph(
            f"Process noise is the discrete white-noise-acceleration model with &sigma;<sub>a</sub> = {kf_sigma_a:g} m/s<sup>2</sup>; "
            f"measurement noise is <b>R</b> = ({kf_sigma_z:g} m)<sup>2</sup> <b>I</b>, reflecting jitter of the box contact point after the homography. "
            "This filter is separate from the box-motion Kalman filter inside ByteTrack: ByteTrack's filter works in pixels for association, "
            "OptiFlow's works in metres for speed.",
            S["AcademicBody"],
        ))

        kf_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Moving-Average Smoothing:</i> A moving average lags by about half its window and does not use measurement "
            "uncertainty. The Kalman filter weights each measurement through its gain, handles irregular frame intervals through <i>dt</i>, "
            "and gives velocity directly as part of the state.<br/>"
            "• <i>vs. Particle Filtering:</i> Particle filters handle non-linear models but need many particles per vehicle. With a linear "
            "constant-velocity model and Gaussian noise assumptions, the Kalman filter is the exact Bayesian solution and costs a few "
            "4&times;4 matrix operations per track per frame."
        )
        story.append(Paragraph(kf_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.3 Motion-state classification
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.3. Kinematic Velocity Decomposition & Queue Isolation Algorithm", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/analysis/kinematics.py</code> · <code>VehicleKinematics.update()</code>, <code>KinematicLaneCounter.update()</code>", S["AcademicAnnotation"]))

        vd_desc = (
            "<b>Mathematical Formulation:</b> Treating every box inside an approach as a waiting vehicle confuses a moving platoon with a "
            "queue. OptiFlow classifies each track from its Kalman-filtered ground speed:"
        )
        story.append(Paragraph(vd_desc, S["AcademicBody"]))
        story.append(Paragraph("<i>v<sub>i</sub></i> = ( <i>V<sub>x</sub></i><sup>2</sup> + <i>V<sub>y</sub></i><sup>2</sup> )<sup>1/2</sup> &times; 3.6 &nbsp; (km/h)", S["AcademicEquation"]))
        story.append(Paragraph(
            f"A vehicle is <b>HALTED</b> (part of the standing queue) when <i>v<sub>i</sub></i> &lt; {kin.HALTED_KMH:g} km/h has held for at least "
            f"{kin.HALT_HOLD_S:g} s (hysteresis); <b>FLOWING</b> when <i>v<sub>i</sub></i> &ge; {kin.FLOWING_KMH:g} km/h; and <b>CREEPING</b> in between. "
            "Halted vehicles, weighted by PCU, form the per-approach queue demand used by the actuated controller.",
            S["AcademicBody"],
        ))

        vd_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Static Region-of-Interest (ROI) Box Counting:</i> Static counting cannot tell a vehicle stuck in a queue from one "
            "passing at the speed limit, so a busy but moving approach looks like a long queue.<br/>"
            "• <i>vs. Pixel-Level Optical Flow (MOG2 / Farneback):</i> Pixel-level methods are sensitive to lighting changes, headlight "
            "reflections and camera sway. Tracking object centroids on the ground plane is less affected by those effects."
        )
        story.append(Paragraph(vd_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.4 Homography (IPM)
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.4. Four-Point Planar Homography for Inverse Perspective Mapping (IPM)", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/analysis/ipm.py</code> · Class: <code>IPMTransformer</code>; per-approach configs in <code>src/analysis/ipm_calibration.py</code>", S["AcademicAnnotation"]))

        ipm_desc = (
            "<b>Mathematical Formulation:</b> Perspective foreshortening means a pixel near the horizon covers much more road than a pixel "
            "near the camera, so pixel distances are not metric. OptiFlow maps the image plane (<i>u</i>, <i>v</i>) to the road plane "
            "(<i>X</i>, <i>Y</i>) with a 3&times;3 homography <b>H</b>:"
        )
        story.append(Paragraph(ipm_desc, S["AcademicBody"]))
        story.append(Paragraph("[<i>X</i>, <i>Y</i>, 1]<sup><i>T</i></sup> &sim; <b>H</b> [<i>u</i>, <i>v</i>, 1]<sup><i>T</i></sup>", S["AcademicEquation"]))
        story.append(Paragraph(
            "<b>H</b> is obtained from exactly four image-to-ground point pairs with OpenCV's <code>cv2.getPerspectiveTransform</code>, which "
            "solves the eight unknowns of <b>H</b> (with <i>h</i><sub>33</sub> = 1) from the eight linear equations the four pairs give. "
            "Points are mapped with <code>cv2.perspectiveTransform</code>, and the distance to the stop line is "
            "<i>d<sub>i</sub></i> = |<i>Y<sub>i</sub></i> - <i>Y</i><sub>stop</sub>|. When no calibration is supplied, "
            "<code>IPMTransformer</code> uses a default heuristic trapezoid mapped to a 7 m &times; 50 m road section; Studio 01 "
            "has a calibration panel where the operator marks 4 road points forming a measured rectangle; without it, this default "
            "(scaled to the frame size) is used and the dashboard labels metric outputs as uncalibrated. "
            "<code>tests/test_kalman.py</code> drives a vehicle at a constant 10 m/s (36 km/h) near and far from the camera: through the "
            "homography plus Kalman filter both readings are within 10% of 36 km/h, while a flat pixel-to-metre scale gives readings that "
            "differ by more than a factor of 1.5.",
            S["AcademicBody"],
        ))

        ipm_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. A Flat Pixel-to-Metre Scale:</i> One scale factor ignores perspective; far vehicles move fewer pixels per metre and "
            "appear slower (see the unit test above).<br/>"
            "• <i>vs. Stereo Vision or LiDAR:</i> Both give metric depth directly but need extra hardware and calibration. A planar homography "
            "needs only four known ground points on an existing single camera, at the cost of assuming a flat road."
        )
        story.append(Paragraph(ipm_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.5 Saturation flow
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.5. Discharge Headway & Saturation Flow Calibration", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/analysis/saturation.py</code> · Class: <code>SaturationFlowCalibrator</code>; SUMO calibration in <code>reports/sumo_pcu_calibration.json</code>", S["AcademicAnnotation"]))

        sat_desc = (
            f"<b>Mathematical Formulation:</b> The timing modules use the HCM base saturation flow <i>s</i><sub>0</sub> = "
            f"{config.SATURATION_FLOW:,.0f} PCU/h/lane by default. Actual discharge depends on driver behaviour and fleet mix. "
            "<code>SaturationFlowCalibrator</code> records the time <i>t<sub>k</sub></i> at which the <i>k</i>-th queued vehicle crosses the "
            "stop line during green. For vehicles <i>k</i> &ge; 4 (after start-up lost time) the headway is "
            "<i>h<sub>k</sub></i> = <i>t<sub>k</sub></i> - <i>t</i><sub><i>k</i>-1</sub>; headways outside 0.8&ndash;4.0 s are rejected, and the rest "
            "are smoothed with an exponential moving average:"
        )
        story.append(Paragraph(sat_desc, S["AcademicBody"]))
        story.append(Paragraph(f"&macr;h<sub><i>t</i></sub> = &alpha; &middot; <i>h<sub>k</sub></i> + (1 - &alpha;) &middot; &macr;h<sub><i>t</i>-1</sub> &nbsp;(&alpha; = {sat_cal_obj.ema_alpha:g}), &nbsp;&nbsp;&nbsp; <i>s</i><sub>cal</sub> = 3600 / &macr;h<sub><i>t</i></sub>", S["AcademicEquation"]))
        story.append(Paragraph(
            f"The estimate is used only after at least three valid headways and is clamped to "
            f"[{sat_cal_obj.min_saturation:,.0f}, {sat_cal_obj.max_saturation:,.0f}] PCU/h/lane. The calibrator is a standalone module and is "
            "not yet wired into the live video pipeline. Separately, discharge headways measured in SUMO for the mixed-traffic "
            f"scenario give a saturation flow of about {sat_cal:,.0f} veh/h/lane (Section 2.6).",
            S["AcademicBody"],
        ))

        sat_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Fixed Handbook Constants:</i> A fixed saturation flow that is too high makes Webster's method under-allocate green.<br/>"
            "• <i>vs. One-Off Field Surveys:</i> Manual stopwatch headway counts describe one day; a headway calibrator can in principle "
            "update from observed departures. In this project that live use is future work."
        )
        story.append(Paragraph(sat_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.6 PCU weighting
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.6. Modal Passenger Car Unit (PCU) Equivalency Weighting", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/analysis/pcu.py</code>, factors in <code>src/config.py</code> (marked NOT VERIFIED against the IRC:106-1990 text)", S["AcademicAnnotation"]))

        pcu_desc = (
            "<b>Mathematical Formulation:</b> In mixed traffic a motorcycle and a bus do not use the same road space or discharge time. "
            f"OptiFlow converts class counts to PCU with literature factors from <code>src/config.py</code>: {pcu_lit_txt}. "
            "These are commonly cited literature values; they have not been checked against the IRC:106-1990 document text. "
            "Approach demand is the inner product:"
        )
        story.append(Paragraph(pcu_desc, S["AcademicBody"]))
        story.append(Paragraph("<i>V</i><sub>PCU</sub> = &sum;<sub><i>c</i> &isin; Classes</sub> <i>N<sub>c</sub></i> &times; <i>w<sub>c</sub></i>", S["AcademicEquation"]))
        story.append(Paragraph(
            "<b>Measured effect (SUMO, mixed traffic, paired seeds):</b> calibrating discharge headways in SUMO gives effective PCUs of "
            f"{eff_pcu_txt} (car = 1.0), well below the literature values for heavy vehicles. Compared with naive vehicle counting, the "
            f"Webster plan built from literature PCUs gave {vr.pct(pcu_h['literature_vs_naive_pct'])} delay "
            f"(95% CI of the delay reduction [{lit_lo:.1f}, {lit_hi:.1f}] s/veh): {lit_verdict}. The plan built from calibrated PCUs gave "
            f"{vr.pct(pcu_h['calibrated_vs_naive_pct'], 2)} delay (CI [{cal_lo:.1f}, {cal_hi:.1f}] s/veh): {cal_verdict}. "
            "Conclusion: PCU weighting helps only when the factors are calibrated to local discharge behaviour; uncalibrated literature "
            "factors can make a plan worse.",
            S["AcademicBody"],
        ))

        pcu_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Unweighted 1:1 Vehicle Count:</i> Counting a motorcycle the same as a bus misstates the green time each approach needs; "
            "the experiment above shows the weights must still be calibrated.<br/>"
            "• <i>vs. Bounding Box Area Occupancy:</i> Box area tracks road space in the image but depends on perspective and ignores "
            "acceleration and discharge behaviour, which is what PCU is meant to capture."
        )
        story.append(Paragraph(pcu_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.7 Webster
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.7. Webster's Optimum Delay Cycle Formulation & Split Allocation", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/webster.py</code> · Functions: <code>webster_cycle()</code>, <code>webster_greens()</code>, <code>optimize()</code>", S["AcademicAnnotation"]))

        web_desc = (
            "<b>Mathematical Formulation:</b> Webster (1958) showed that average delay at an isolated signal is roughly convex in cycle "
            "length <i>C</i>: short cycles waste a large share of time as lost time, long cycles make queues wait longer. Minimising his "
            "delay approximation gives the cycle length:"
        )
        story.append(Paragraph(web_desc, S["AcademicBody"]))
        story.append(Paragraph("<i>C</i><sub>0</sub> = (1.5 <i>L</i> + 5) / (1 - &sum; <i>y<sub>i</sub></i>)", S["AcademicEquation"]))
        story.append(Paragraph(
            f"where <i>L</i> is the total lost time ({config.LOST_TIME_PER_PHASE:g} s per phase in <code>src/config.py</code>) and "
            "<i>y<sub>i</sub></i> = <i>q<sub>i</sub></i> / <i>s<sub>i</sub></i> is the critical flow ratio of phase <i>i</i>. Green is split in "
            "proportion to flow ratios: <i>g<sub>i</sub></i> = (<i>C</i><sub>0</sub> - <i>L</i>) &times; (<i>y<sub>i</sub></i> / <i>Y</i>). "
            f"The code clamps the cycle to [{config.MIN_CYCLE:g}, {config.MAX_CYCLE:g}] s and each green to "
            f"[{config.MIN_GREEN:g}, {config.MAX_GREEN:g}] s, redistributing any residual among unclamped phases. When <i>Y</i> &ge; 1 no "
            "finite optimum exists, so the maximum cycle is returned with an oversaturation flag. Webster's method is an established "
            "technique, not an original contribution; the project's contribution is producing <i>q<sub>i</sub></i> from camera-based queue estimates.",
            S["AcademicBody"],
        ))

        web_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. A Single Fixed Plan:</i> A fixed plan cannot follow peak/off-peak changes in demand.<br/>"
            "• <i>vs. Greedy 'Longest Queue First' Heuristics:</i> Greedy rules can starve low-volume side streets.<br/>"
            "• <i>vs. A Neural Controller Alone:</i> A learned policy has no closed-form justification and can behave unexpectedly "
            "outside its training distribution. Webster's formula is deterministic, cheap and easy to audit."
        )
        story.append(Paragraph(web_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.8 Webster delay model
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.8. Webster (1958) Average Control Delay Model", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/delay.py</code> · Functions: <code>webster_delay()</code>, <code>compare()</code>", S["AcademicAnnotation"]))

        hcm_desc = (
            "<b>Mathematical Formulation:</b> To compare a candidate plan with a fixed plan analytically, OptiFlow computes Webster's "
            "per-approach average delay (seconds per vehicle):"
        )
        story.append(Paragraph(hcm_desc, S["AcademicBody"]))
        story.append(Paragraph("<i>d</i> = <i>C</i>(1 - &lambda;)<sup>2</sup> / [2(1 - min(1, <i>x</i>)&lambda;)] + <i>x</i><sup>2</sup> / [2<i>q</i>(1 - <i>x</i>)] - 0.65 (<i>C</i>/<i>q</i><sup>2</sup>)<sup>1/3</sup> <i>x</i><sup>(2+5&lambda;)</sup>", S["AcademicEquation"]))
        story.append(Paragraph(
            "where &lambda; = <i>g</i>/<i>C</i>, <i>q</i> is arrival flow (PCU/s), and <i>x</i> = <i>q</i> / (&lambda;<i>s</i>) is the degree of "
            "saturation. The three terms are uniform delay, random overflow delay and Webster's empirical correction (applied only when "
            "<i>x</i> &lt; 1). Because the overflow term diverges at <i>x</i> = 1, the code caps <i>x</i> at 0.98 in the formula and flags "
            "the approach as oversaturated. Approach delays are flow-weighted into an intersection average. The project does not "
            "implement the HCM incremental or initial-queue delay terms, and does not assign HCM Level of Service.",
            S["AcademicBody"],
        ))

        hcm_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Queue-Length-Only Metrics:</i> Queue length measures the standing queue but not how long vehicles wait.<br/>"
            "• <i>vs. Simulation Delay Only:</i> Microsimulation delay requires many seeded runs; the analytical formula gives an instant "
            "estimate for the dashboard. Simulation remains the reference for reported results (Sections 2.13 and 2.15)."
        )
        story.append(Paragraph(hcm_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.9 Regime switching
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.9. Regime Switching for Near-Capacity and Oversaturated Demand", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/dual_regime.py</code> · Class: <code>DualRegimeOptimizer</code>", S["AcademicAnnotation"]))

        dr_desc = (
            "<b>Mathematical Formulation:</b> Webster's denominator (1 - <i>Y</i>) approaches zero as demand approaches capacity, so the "
            "formula yields very long or undefined cycles. Despite its file name, the optimiser uses three regimes:"
        )
        story.append(Paragraph(dr_desc, S["AcademicBody"]))
        story.append(Paragraph(
            f"• <b>Regime 1, undersaturated (<i>Y</i> &lt; {dro.regime1_threshold:g}):</b> standard Webster cycle and splits, cycle clamped to "
            f"[{dro.min_cycle:g}, {dro.max_cycle:g}] s.<br/>"
            f"• <b>Regime 2, near capacity ({dro.regime1_threshold:g} &le; <i>Y</i> &lt; {dro.regime2_threshold:g}):</b> the cycle is stretched to "
            f"{r2_cycle:g} s and green is split in proportion to flow ratios to equalise degrees of saturation.<br/>"
            f"• <b>Regime 3, oversaturated (<i>Y</i> &ge; {dro.regime2_threshold:g}):</b> Webster is bypassed and the cycle is locked at "
            f"<i>C</i><sub>max</sub> = {dro.max_cycle:g} s. The highest-ratio (bottleneck) phase receives the remaining green to flush its "
            "standing queue, while the other phases get a short metered green (at least the minimum green, at most 18 s).",
            S["AcademicBody"],
        ))

        dr_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Clamping Alone:</i> Clamping the Webster cycle avoids the singularity but keeps proportional splits that no longer "
            "minimise anything once demand exceeds capacity.<br/>"
            "• <i>Limitation:</i> Regime 3 meters non-bottleneck phases by a fixed rule; it does not measure downstream link storage. "
            "Spillback-aware gating based on downstream queue sensing is future work."
        )
        story.append(Paragraph(dr_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.10 Actuated controller
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.10. Closed-Loop Demand-Actuated Gap-Out &amp; Max-Out State Machine", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/actuator.py</code> · Class: <code>AdaptiveActuator</code>, method <code>step()</code>", S["AcademicAnnotation"]))

        gap_desc = (
            "<b>Mathematical Formulation:</b> At every controller step the actuator reads the kinematic snapshot (halted PCU per approach, "
            "flowing vehicles on the active approach). The gap &Delta;<i>t</i> is the time since a flowing vehicle was last seen on the active "
            "approach. During green, the rules are evaluated in this order:<br/>"
            f"1. <b>Minimum green (<i>g</i><sub>min</sub> = {config.MIN_GREEN:g} s):</b> green is always held this long.<br/>"
            "2. <b>Rest in green:</b> if no conflicting approach has halted demand, green stays on the active approach.<br/>"
            f"3. <b>Max-out (<i>g</i><sub>max</sub> = {config.MAX_GREEN:g} s):</b> with a conflicting call waiting, green ends when it reaches the maximum.<br/>"
            "4. <b>Dilemma-zone extension:</b> green is extended while a fast vehicle is still arriving (Section 2.11).<br/>"
            f"5. <b>Gap-out:</b> if &Delta;<i>t</i> &ge; {act_gap:g} s, the approach has cleared and green ends early.<br/>"
            f"Green is followed by the ITE yellow ({clr['yellow_s']:.2f} s) and all-red ({clr['all_red_s']:.2f} s) intervals. "
            "Max-out is deliberately checked before the dilemma-zone rule, so an extension can never hold green past the maximum. "
            "An earlier version checked them in the other order; that bug was fixed and is covered by a unit test."
        )
        story.append(Paragraph(gap_desc, S["AcademicBody"]))

        gap_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Fixed Green Intervals:</i> Fixed green keeps serving an approach after its queue has cleared.<br/>"
            "• <i>vs. Gap-Out Without Min/Max Bounds:</i> Without a minimum, green can end after a couple of seconds; without a maximum, "
            "continuous arrivals can starve the cross street."
        )
        story.append(Paragraph(gap_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.11 Dilemma zone & ITE clearance
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.11. Dilemma Zone Protection & ITE Clearance Intervals", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/clearance.py</code> (ITE intervals) · <code>src/decision/actuator.py</code> (extension rule in <code>AdaptiveActuator.step()</code>)", S["AcademicAnnotation"]))

        dz_desc = (
            "<b>Background:</b> At the onset of yellow, a driver at speed <i>v</i> and distance <i>x</i> from the stop line may be unable "
            "either to stop comfortably or to clear the intersection before red (the Type II dilemma zone). With perception-reaction time "
            "<i>t</i><sub>r</sub> and deceleration <i>a</i>:"
        )
        story.append(Paragraph(dz_desc, S["AcademicBody"]))
        story.append(Paragraph("<b>Stopping distance:</b> <i>x</i><sub>stop</sub> = <i>v</i> &middot; <i>t</i><sub>r</sub> + <i>v</i><sup>2</sup> / (2 <i>a</i>)", S["AcademicEquation"]))
        story.append(Paragraph(
            "The ITE change and clearance intervals are sized so that a driver at the critical distance can either stop or proceed. "
            "<code>src/decision/clearance.py</code> implements:",
            S["AcademicBody"],
        ))
        story.append(Paragraph("<b>Yellow:</b> <i>Y</i> = <i>t</i><sub>r</sub> + <i>v</i> / (2<i>a</i> + 2<i>gG</i>), &nbsp;&nbsp;&nbsp; <b>All-red:</b> <i>R</i> = (<i>W</i> + <i>L</i>) / <i>v</i>", S["AcademicEquation"]))
        story.append(Paragraph(
            f"with <i>t</i><sub>r</sub> = {clr_mod.REACTION_TIME_S:g} s, <i>a</i> = {clr_mod.COMFORT_DECEL_MPS2:g} m/s<sup>2</sup>, "
            f"design vehicle length <i>L</i> = {clr_mod.DESIGN_VEHICLE_LENGTH_M:g} m and level grade. For a {clr_mod.DESIGN_THROUGH_SPEED_KMH:g} km/h "
            f"through approach and a {clr_mod.THROUGH_CROSSING_M:g} m crossing this gives yellow {clr['yellow_s']:.2f} s and all-red "
            f"{clr['all_red_s']:.2f} s; for protected lefts ({clr_mod.LEFT_TURN_SPEED_KMH:g} km/h, {clr_mod.LEFT_TURN_PATH_M:g} m) yellow "
            f"{clr['left_yellow_s']:.2f} s and all-red {clr['left_all_red_s']:.2f} s. Yellow is bounded to "
            f"[{clr_mod.MIN_YELLOW_S:g}, {clr_mod.MAX_YELLOW_S:g}] s. These values are used by the NEMA dual ring, the actuator, the fail-safe, "
            "preemption and the live policy; preemption never shortens yellow below 3 s (MUTCD). "
            "The actuator's dilemma-zone rule is a simplified proxy, not a per-vehicle <i>x</i><sub>stop</sub> check: green is extended "
            "when the active approach's flowing lanes average above 30 km/h and a flowing vehicle was seen within the last 2.5 s, "
            "and the extension is always subject to max-out.",
            S["AcademicBody"],
        ))

        dz_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. A Single Fixed 3 s Yellow:</i> A fixed yellow ignores approach speed; the ITE formula lengthens yellow as speed rises.<br/>"
            "• <i>vs. Per-Vehicle Trajectory Prediction:</i> A full per-vehicle dilemma-zone check needs reliable metric distance and speed "
            "for every vehicle; the speed-and-gap proxy is simpler and relies only on the snapshot the actuator already has."
        )
        story.append(Paragraph(dz_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.12 NEMA dual ring
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.12. NEMA TS 2 Style Dual-Ring 8-Phase Controller with Barrier Synchronisation", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/nema_dual_ring.py</code> · Class: <code>NEMADualRingController</code>; max-pressure policy in <code>src/rl/nema_agent.py</code>", S["AcademicAnnotation"]))

        nema_desc = (
            "<b>Mathematical Formulation:</b> The controller follows the NEMA TS 2 dual-ring structure for a four-leg intersection. "
            "<b>Ring 1</b> runs Phases 1 (SB Left), 2 (NB Through), 3 (WB Left) and 4 (EB Through); "
            "<b>Ring 2</b> runs Phases 5 (NB Left), 6 (SB Through), 7 (EB Left) and 8 (WB Through). "
            "A barrier separates the North-South stage (1, 2, 5, 6) from the East-West stage (3, 4, 7, 8). "
            "<b>Neither ring may cross the barrier until both rings have finished their yellow and all-red intervals</b>: "
            "pairs 1+5, 1+6, 2+5 and 2+6 may run together, but Phase 2 can never run with Phase 4. Within a phase, gap-out occurs when "
            f"the headway exceeds the vehicle extension ({p2.vehicle_extension_s:g} s) after minimum green and a conflicting call exists; "
            f"max-out ends green at the phase maximum (through phases {p2.min_green_s:g}/{p2.max_green_s:g} s min/max for Phase 2, protected "
            f"lefts {p1.min_green_s:g}/{p1.max_green_s:g} s for Phase 1). Each phase uses its configured ITE yellow and all-red, including during "
            "preemption. At every step the controller asserts that any two concurrent greens are a legal pair. "
            "An optional max-pressure policy (<code>src/rl/nema_agent.py</code>) compares summed queues of the active and cross stages and "
            "requests an early barrier crossing when the cross stage's queue exceeds the active one."
        )
        story.append(Paragraph(nema_desc, S["AcademicBody"]))

        nema_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Single-Ring Sequencing:</i> A single ring serves one movement at a time, so compatible lefts and throughs cannot "
            "overlap.<br/>"
            "• <i>vs. Unconstrained Learned Phase Selection:</i> A learned model without interlocks could in principle request conflicting "
            "greens. The barrier logic and the compatibility assertion reject that in software; a field controller would additionally rely "
            "on a hardware conflict monitor, which this project does not include."
        )
        story.append(Paragraph(nema_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.13 PPO
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.13. Proximal Policy Optimization (PPO) Deep Actor-Critic RL", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/rl/train.py</code>, <code>src/sumo/env.py</code>, <code>src/rl/evaluate.py</code> · Stable-Baselines3 PPO, actor-critic MLP", S["AcademicAnnotation"]))

        ppo_desc = (
            "<b>Mathematical Formulation:</b> OptiFlow trains a PPO agent on a single SUMO intersection through TraCI. "
            "The policy &pi;<sub>&theta;</sub> maximises the clipped surrogate objective:"
        )
        story.append(Paragraph(ppo_desc, S["AcademicBody"]))
        story.append(Paragraph("<i>L</i><sup>CLIP</sup>(&theta;) = &Ecirc;<sub><i>t</i></sub> [ min( <i>r<sub>t</sub></i>(&theta;) &Acirc;<sub><i>t</i></sub>, &nbsp; clip(<i>r<sub>t</sub></i>(&theta;), 1 - &epsilon;, 1 + &epsilon;) &Acirc;<sub><i>t</i></sub> ) ]", S["AcademicEquation"]))
        story.append(Paragraph(
            "where <i>r<sub>t</sub></i>(&theta;) = &pi;<sub>&theta;</sub>(<i>a<sub>t</sub></i> | <i>s<sub>t</sub></i>) / &pi;<sub>&theta;<sub>old</sub></sub>(<i>a<sub>t</sub></i> | <i>s<sub>t</sub></i>), "
            "&epsilon; = 0.2, and &Acirc;<sub><i>t</i></sub> is the Generalized Advantage Estimate with &gamma; = 0.99 and &lambda; = 0.95 "
            "(hyperparameters set in <code>src/rl/train.py</code>). With the default <i>delay</i> reward, each decision step's reward is minus "
            "the vehicle-seconds of delay accumulated during that step (queued vehicles plus vehicles not yet inserted, summed every simulated "
            "second, scaled by 1/100).",
            S["AcademicBody"],
        ))
        story.append(Paragraph(
            f"<b>Evaluation:</b> {rl_seeds} paired seeds with Bernoulli arrivals, normal and stress demand. Delay metric: "
            f"{_esc(vr.rl_metric())}. An earlier evaluator was biased (it sampled throughput once per 5 s step and divided waiting time by "
            "arrivals) and has been replaced. Results against Fixed-Time, generated from the current data:<br/>"
            f"{_rl_results_html()}",
            S["AcademicBody"],
        ))

        ppo_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Deep Q-Networks (DQN):</i> DQN is off-policy and value-based and is known to overestimate action values. PPO is a "
            "widely used on-policy baseline that is simple to tune. We did not run a DQN comparison.<br/>"
            "• <i>vs. Unclipped Policy Gradients (A2C / REINFORCE):</i> Without clipping, one large update can move the policy far from the "
            "data it was trained on; PPO's clip limits the size of each update."
        )
        story.append(Paragraph(ppo_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.14 Robertson
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.14. Robertson's Recursive Platoon Dispersion Model", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/corridor_coordinator.py</code> · Class: <code>RobertsonPlatoonParams</code>", S["AcademicAnnotation"]))

        rob_desc = (
            "<b>Mathematical Formulation:</b> A platoon released at green spreads out as it travels because drivers choose different "
            "speeds. OptiFlow implements Robertson's (1969) recursive dispersion model on 1 s bins:"
        )
        story.append(Paragraph(rob_desc, S["AcademicBody"]))
        story.append(Paragraph("<i>q</i><sub>d</sub>(<i>t</i>) = <i>F</i> &middot; <i>q</i><sub>u</sub>(<i>t</i> - <i>T</i>') + (1 - <i>F</i>) &middot; <i>q</i><sub>d</sub>(<i>t</i> - 1), &nbsp;&nbsp;&nbsp; <i>F</i> = 1 / (1 + &alpha;&beta;<i>T</i>), &nbsp;&nbsp; <i>T</i>' = &beta;<i>T</i>", S["AcademicEquation"]))
        story.append(Paragraph(
            "where <i>q</i><sub>u</sub> is the upstream discharge profile, <i>q</i><sub>d</sub> the downstream arrival profile and <i>T</i> the "
            f"link travel time at progression speed. The code uses &alpha; = {rob.alpha:g} and &beta; = {rob.beta:g} and runs the recursion for "
            "several cycles so the profile reaches periodic steady state. For the corridor links "
            f"({ccfg.d12_m:g} m and {ccfg.d23_m:g} m at {ccfg.progression_speed_kmh:g} km/h) this gives <i>F</i> = {F_txt}. "
            "The coordinator uses the dispersed profile to predict the share of arrivals that meet green for a given set of offsets.",
            S["AcademicBody"],
        ))

        rob_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Compact Platoon Assumption:</i> A rigid platoon ignores speed spread, so the tail of the platoon is predicted to arrive "
            "earlier than it does.<br/>"
            "• <i>vs. LWR Hydrodynamic Models:</i> Solving the continuous conservation law needs a numerical scheme (e.g. Godunov) on a "
            "spatial grid; Robertson's recursion is one multiply-add per time bin and is the model used in TRANSYT."
        )
        story.append(Paragraph(rob_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.15 Green wave
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.15. Green-Wave Offsets & Progression Bandwidth", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/corridor_coordinator.py</code> · Class: <code>CorridorCoordinator</code>; SUMO experiment results in <code>reports/results_summary.json</code>", S["AcademicAnnotation"]))

        ts_desc = (
            f"<b>Mathematical Formulation:</b> The SUMO corridor has three junctions over {corridor_len:g} m (J1 North Gate, J2 Central Plaza, "
            f"J3 South Boulevard). All junctions share a common cycle <i>C</i> = {cor['cycle_s']:g} s with {arterial_green:g} s of arterial green per cycle. "
            "Offsets for the southbound progression are:"
        )
        story.append(Paragraph(ts_desc, S["AcademicBody"]))
        story.append(Paragraph("&theta;<sub><i>k</i></sub> = ( <i>D</i><sub>1,<i>k</i></sub> / <i>V</i><sub>prog</sub> ) mod <i>C</i>", S["AcademicEquation"]))
        story.append(Paragraph(
            f"With <i>V</i><sub>prog</sub> = {ccfg.progression_speed_kmh:g} km/h this gives {offsets_txt}. The offsets come directly from "
            "geometry and speed; they are not iteratively optimised. The coordinator computes the through-band width for the coordinated "
            "direction and can shift offsets for standing queues (&theta;* = &theta; - <i>t</i><sub>clearance</sub>). "
            f"<b>Measured in SUMO ({cor['n_seeds']} paired seeds, 95% CIs):</b> at design demand (v/c {cor['design_v_over_c']:.2f}), green-wave "
            f"offsets reduced progressed-direction travel time by {cor['travel_time_reduction_pct']:.1f}% (CI of the reduction "
            f"[{tt_lo:.1f}, {tt_hi:.1f}] s) and stops by {cor['stops_reduction_pct']:.1f}% (CI [{st_lo:.2f}, {st_hi:.2f}] stops/veh) "
            "compared with simultaneous offsets. The opposite direction's travel time fell by "
            f"{cor['opposite_direction_travel_time_reduction_pct']:.1f}% versus simultaneous offsets, but it had more stops than with random "
            "offsets, a trade-off of one-way progression. Under oversaturated demand (v/c "
            f"{cor['oversaturated_v_over_c']:.2f}) travel time fell by {cor['oversaturated_travel_time_reduction_pct']:.1f}%.",
            S["AcademicBody"],
        ))

        ts_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Independent Uncoordinated Signals:</i> Independent signals release platoons without regard to the next junction's "
            "phase, so platoons often arrive on red.<br/>"
            "• <i>vs. Full Two-Way Bandwidth Optimisation (e.g. MAXBAND):</i> A mixed-integer optimiser can balance both directions; the "
            "simple offset rule favours one direction, which the measured opposite-direction stops reflect."
        )
        story.append(Paragraph(ts_why, S["AcademicBody"]))
        story.append(Spacer(1, 6))

        # ----------------------------------------------------------------------
        # 2.16 Fail-safe watchdog
        # ----------------------------------------------------------------------
        story.append(Paragraph("2.16. Software Watchdog Heartbeat &amp; Pre-Timed Fallback", S["AcademicH2"]))
        story.append(Paragraph("<b>Code Location:</b> <code>src/decision/fail_safe.py</code> · Class: <code>NEMAFailSafeWatchdog</code>", S["AcademicAnnotation"]))

        fs_desc = (
            "<b>Mathematical Formulation:</b> If the camera is blocked or the stream stops, the signal must not be left in an undefined "
            "state. The watchdog checks three conditions: (1) <b>feed timeout</b>, no healthy frame for more than "
            f"{wd.timeout_s:g} s; (2) <b>lens occlusion / blackout</b>, frame pixel variance below {wd.min_variance:g}; and (3) <b>corrupt frame</b>, "
            "an empty or zero-dimension frame. On any failure it enters FAILSAFE_ACTIVE and runs a pre-timed fixed-cycle plan "
            f"({wd.fallback_green_s:g} s green per phase, then ITE yellow {clr['yellow_s']:.2f} s and all-red {clr['all_red_s']:.2f} s). "
            f"It returns to adaptive control only after {wd.recovery_window_s:g} s of continuous healthy frames."
        )
        story.append(Paragraph(fs_desc, S["AcademicBody"]))

        fs_why = (
            "<b>Why Chosen vs. Alternatives:</b><br/>"
            "• <i>vs. Try/Catch Exception Handling Alone:</i> Exceptions do not catch a stream that silently stops or a covered lens; a "
            "heartbeat and image-variance check do.<br/>"
            "• <i>Limitation:</i> This is a software watchdog in the same process. It does not replace a hardware conflict monitor or "
            "an independent watchdog timer, which a field installation would need."
        )
        story.append(Paragraph(fs_why, S["AcademicBody"]))
        story.append(Spacer(1, 14))

        # ======================================================================
        # 5. SECTION 3: TRADE-OFF MATRIX
        # ======================================================================
        story.append(Paragraph("3. Systematic Comparative Trade-Off Analysis Matrix", S["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=8))

        matrix_intro = (
            "The following table summarises the trade-offs behind each choice. Where a claim rests on an experiment, the figure is "
            "read from the results file; elsewhere the rationale is qualitative."
        )
        story.append(Paragraph(matrix_intro, S["AcademicBody"]))

        def _row(*cells: str) -> list:
            return [Paragraph(c, S["AcademicTableCell"]) for c in cells]

        tradeoff_data = [
            [
                Paragraph("<b>Algorithm Domain</b>", S["AcademicTableHead"]),
                Paragraph("<b>OptiFlow Choice</b>", S["AcademicTableHead"]),
                Paragraph("<b>Alternatives Rejected</b>", S["AcademicTableHead"]),
                Paragraph("<b>Complexity</b>", S["AcademicTableHead"]),
                Paragraph("<b>Decisive Rationale for Selection</b>", S["AcademicTableHead"]),
            ],
            _row("<b>Object Tracking</b>", "ByteTrack (Ultralytics)", "SORT, DeepSORT, FairMOT",
                 "<i>O</i>(<i>N</i> &middot; <i>M</i>)",
                 "Keeps low-confidence (occluded) detections in a second matching round without a Re-ID network."),
            _row("<b>Speed Estimation</b>", "4-state CV Kalman on ground plane", "Moving average, particle filter",
                 "<i>O</i>(1) per track",
                 "Uses measurement uncertainty and variable <i>dt</i>; velocity is part of the state."),
            _row("<b>Spatial Metric</b>", "4-point homography (cv2.getPerspectiveTransform)", "Flat pixel scale, stereo, LiDAR",
                 "<i>O</i>(1) per point",
                 "Perspective-correct metres from one camera; assumes a flat road and four known ground points."),
            _row("<b>Flow Equivalency</b>", "PCU weighting (literature factors)", "1:1 count, box-area occupancy",
                 "<i>O</i>(<i>K</i>)",
                 f"In SUMO, literature PCUs gave {vr.pct(pcu_h['literature_vs_naive_pct'])} delay vs. naive counting; "
                 f"calibrated PCUs gave {vr.pct(pcu_h['calibrated_vs_naive_pct'], 2)}. Factors must be calibrated."),
            _row("<b>Delay Optimization</b>", "Webster cycle &amp; splits", "Fixed-time plans, greedy queue thresholds",
                 "<i>O</i>(phases)",
                 "Closed-form, deterministic and auditable; clamped to practical cycle and green limits."),
            _row("<b>Saturation Guard</b>", "Three-regime optimiser", "Unconstrained Webster",
                 "<i>O</i>(1)",
                 f"Avoids the (1 - <i>Y</i>) singularity; locks <i>C</i><sub>max</sub> and meters non-bottleneck phases when <i>Y</i> &ge; {dro.regime2_threshold:g}."),
            _row("<b>Safety Actuation</b>", "NEMA-style dual ring + gap-out", "Single-ring sequencing, free learned phase flipping",
                 "<i>O</i>(1) per step",
                 "Barrier synchronisation and a runtime compatibility assertion; ITE clearance, yellow never below 3 s."),
            _row("<b>High-Speed Safety</b>", "ITE clearance + speed/gap extension", "Fixed 3.0 s yellow",
                 "<i>O</i>(lanes)",
                 "Yellow grows with approach speed; green extension for fast arrivals, always bounded by max-out."),
            _row("<b>Corridor Wave</b>", "Green-wave offsets + Robertson dispersion", "Uncoordinated signals, LWR models",
                 "<i>O</i>(1) per bin",
                 f"In SUMO at design demand: travel time {vr.pct(-cor['travel_time_reduction_pct'])} and stops "
                 f"{vr.pct(-cor['stops_reduction_pct'])} in the progressed direction vs. simultaneous offsets."),
        ]

        tradeoff_table = Table(tradeoff_data, colWidths=[90, 95, 105, 74, 140])
        tradeoff_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#444444")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(tradeoff_table)
        story.append(Spacer(1, 14))

        # ======================================================================
        # 6. SECTION 4: VIVA DEFENSE MATRIX
        # ======================================================================
        story.append(Paragraph("4. Examiner Defense Matrix (15 Viva Q&As)", S["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=8))

        viva_intro = (
            "This section answers fifteen technical questions examiners and reviewers commonly ask. Answers describe what the code "
            "implements and what the experiments measured, including limitations."
        )
        story.append(Paragraph(viva_intro, S["AcademicBody"]))

        def _qa(q: str, a: str) -> None:
            story.append(Paragraph(q, S["DefenseQ"]))
            story.append(Paragraph(a, S["DefenseA"]))

        _qa(
            "Q1: 'Isn't your project just running a pretrained YOLO, counting cars, and changing lights?'",
            "<b>Answer:</b> No. A plain counter tallies 2D boxes. That fails in three ways: moving vehicles are counted as queued, a "
            "motorcycle counts the same as a bus, and there is no signal-engineering logic (clearance, minimum/maximum green, barriers). "
            f"OptiFlow fine-tunes YOLOv8n on {n_cls} mixed-traffic classes ({cls_names}), reaching mAP@0.5 "
            f"{det['finetuned_map50_7cls']:.3f} and mAP@0.5:0.95 {det['finetuned_map50_95_7cls']:.3f} on the test split. Per-image counts "
            f"have MAE {cnt['mae']:.3f} vehicles, RMSE {cnt['rmse']:.3f}, R<sup>2</sup> {cnt['r2']:.3f} and Pearson <i>r</i> "
            f"{cnt['pearson_r']:.3f}, with an exact count on {cnt['exact_match_pct']:.1f}% of images. Tracks from ByteTrack are projected "
            "to the ground with a 4-point homography, a ground-plane Kalman filter estimates speed, halted vehicles form the PCU queue, "
            "and Webster timing, an actuated controller with ITE clearance and a NEMA-style dual ring turn that into signal decisions.",
        )

        _qa(
            "Q2: 'Why did you use ByteTrack instead of DeepSORT with a Re-ID neural network?'",
            "<b>Answer:</b> DeepSORT runs an appearance network on every box to re-identify vehicles. That adds compute per vehicle, "
            "and many vehicles (same model, same colour) look alike, which limits what appearance adds. ByteTrack associates on motion "
            "and IoU in two stages and keeps low-confidence detections in the second stage, which helps with occlusion in dense traffic. "
            "It is built into Ultralytics, so it needs no extra model. We did not measure tracking accuracy (e.g. MOTA) or compare "
            "trackers on our data; the choice is based on the published design of each method.",
        )

        _qa(
            "Q3: 'Webster's equation divides by (1 - Y). What prevents a divide-by-zero crash during rush hour?'",
            f"<b>Answer:</b> Two things. <code>webster_cycle()</code> returns the maximum cycle ({config.MAX_CYCLE:g} s) with an "
            "oversaturation flag when <i>Y</i> &ge; 1 instead of dividing. And <code>DualRegimeOptimizer</code> leaves Webster before that "
            f"point: below <i>Y</i> = {dro.regime1_threshold:g} it uses Webster; from {dro.regime1_threshold:g} to {dro.regime2_threshold:g} "
            f"it stretches the cycle to {r2_cycle:g} s with proportional splits; at <i>Y</i> &ge; {dro.regime2_threshold:g} it locks the "
            f"cycle at {dro.max_cycle:g} s, gives the bottleneck phase the remaining green and meters the other phases.",
        )

        ppo_q4 = (
            " ".join(f"{name}: {_rl_short(name)}." for name in ppo_names)
            if ppo_names else "No PPO result is present in the current data."
        )
        _qa(
            "Q4: 'Why do you need Webster and NEMA if you already trained a Deep Reinforcement Learning (PPO) agent?'",
            "<b>Answer:</b> Because a learned policy gives no formal guarantees and its benefit has to be shown, not assumed. "
            "PPO is evaluated only in SUMO; the deterministic controllers (Webster timing, the actuated controller and the dual ring) "
            "are the ones that enforce minimum green, ITE clearance and phase compatibility. With the corrected delay metric and "
            f"{rl_seeds} paired seeds, the current data show: {ppo_q4} So RL is a research comparison in this project, not the "
            "controller we rely on.",
        )

        _qa(
            "Q5: 'What is a Dilemma Zone and why does a simple threshold cause accidents?'",
            "<b>Answer:</b> The Type II dilemma zone is the stretch of approach where, at the onset of yellow, a driver can neither stop "
            "comfortably before the stop line nor clear the intersection before red. A yellow that is too short for the approach speed "
            "creates it. OptiFlow sizes yellow with the ITE formula <i>Y</i> = <i>t</i><sub>r</sub> + <i>v</i>/(2<i>a</i> + 2<i>gG</i>) "
            f"({clr['yellow_s']:.2f} s at {clr_mod.DESIGN_THROUGH_SPEED_KMH:g} km/h) and all-red with (<i>W</i> + <i>L</i>)/<i>v</i> "
            f"({clr['all_red_s']:.2f} s for a {clr_mod.THROUGH_CROSSING_M:g} m crossing). In addition, the actuator extends green while fast "
            "vehicles are still arriving (speed above 30 km/h and a vehicle seen within 2.5 s), but never past max green. This is a "
            "simplified proxy rather than a per-vehicle stopping-distance check.",
        )

        _qa(
            "Q6: 'Why do you need Inverse Perspective Mapping (IPM)? Can't you just count vehicles in pixel space?'",
            "<b>Answer:</b> Counting can be done in pixels, but distance and speed cannot: a far vehicle moves fewer pixels per metre "
            "than a near one. OptiFlow computes a 3&times;3 homography from four image-to-ground point pairs with "
            "<code>cv2.getPerspectiveTransform</code> and maps each box's ground-contact point to metres. A unit test shows the effect: "
            "a vehicle at 36 km/h reads within 10% of 36 km/h both near and far through the homography and Kalman filter, while a flat "
            "pixel scale gives readings that differ by more than 1.5&times;. Studio 01 accepts a surveyed 4-point calibration "
            "(tests/test_ipm_survey.py checks it recovers ground coordinates within 2 cm on a synthetic camera); without one its metric values are approximate.",
        )

        _qa(
            "Q7: 'How do you handle occlusions, like a small motorcycle hidden behind a large bus?'",
            "<b>Answer:</b> Through ByteTrack's design: when the motorcycle is partly hidden its detection score drops, but ByteTrack's "
            "second association round matches low-score detections to existing tracklets instead of discarding them. While a vehicle "
            "is fully hidden, ByteTrack's internal Kalman filter keeps predicting its box until the track buffer expires, so the same ID "
            "can be recovered when it reappears. OptiFlow's own ground-plane Kalman filter (Section 2.2) is used for speed, not for "
            "association. Heavy, long occlusions can still cause missed or duplicated tracks; we have not quantified this.",
        )

        _qa(
            "Q8: 'Why did you choose Proximal Policy Optimization (PPO) over Deep Q-Networks (DQN)?'",
            "<b>Answer:</b> PPO is a standard on-policy actor-critic method that works directly with a discrete phase action, is "
            "available in Stable-Baselines3, and is relatively insensitive to hyperparameters. Its clipped objective (&epsilon; = 0.2) limits "
            "how far one update can move the policy. DQN is off-policy and value-based and is known to overestimate action values. "
            "We did not train a DQN agent, so this is a design rationale, not a measured comparison.",
        )

        _qa(
            "Q9: 'Why not let a neural network directly output red, yellow, and green lights?'",
            "<b>Answer:</b> Because a network can make an unsafe request on inputs unlike its training data. In OptiFlow the policy only "
            "proposes the next phase. <code>src/rl/live_policy.py</code> enforces minimum green, the ITE yellow and all-red intervals before "
            "any switch, and the NEMA dual-ring controller only allows legal concurrent pairs and asserts this at every step. These are "
            "software safeguards; a field installation would also need a hardware conflict monitor.",
        )

        _qa(
            "Q10: 'How does Robertson's Platoon Dispersion model work and why can't we assume cars travel at constant spacing?'",
            "<b>Answer:</b> Drivers choose different speeds, so a platoon released at green spreads out along the link. Assuming constant "
            "spacing predicts the platoon tail arriving too early. Robertson's recursion, <i>q</i><sub>d</sub>(<i>t</i>) = <i>F</i> &middot; "
            "<i>q</i><sub>u</sub>(<i>t</i> - <i>T</i>') + (1 - <i>F</i>) &middot; <i>q</i><sub>d</sub>(<i>t</i> - 1), smooths the upstream "
            f"profile with <i>F</i> = 1/(1 + &alpha;&beta;<i>T</i>) (&alpha; = {rob.alpha:g}, &beta; = {rob.beta:g} in the code). OptiFlow uses "
            "it to predict the share of arrivals that meet green for a given set of offsets. The offsets themselves come from distance "
            f"and progression speed: {offsets_txt}.",
        )

        _qa(
            "Q11: 'What happens if the camera cable gets cut, the GPU freezes, or heavy rain obscures the lens?'",
            f"<b>Answer:</b> <code>NEMAFailSafeWatchdog</code> (<code>src/decision/fail_safe.py</code>) triggers if no healthy frame arrives "
            f"for more than {wd.timeout_s:g} s, if frame variance falls below {wd.min_variance:g} (black or covered lens), or if a frame is "
            f"empty. It then runs a pre-timed fixed-cycle plan ({wd.fallback_green_s:g} s green, ITE yellow and all-red) and returns to "
            f"adaptive control only after {wd.recovery_window_s:g} s of healthy frames. It is a software watchdog: if the whole process "
            "freezes, it freezes too, which is why field controllers have an independent hardware watchdog.",
        )

        _qa(
            f"Q12: 'Why calibrate saturation flow instead of using the standard HCM {config.SATURATION_FLOW:,.0f} PCU/h?'",
            f"<b>Answer:</b> The HCM base value assumes ideal lanes and homogeneous cars. In our SUMO mixed-traffic scenario, measured "
            f"discharge headways give about {sat_cal:,.0f} veh/h/lane and effective PCUs of {eff_pcu_txt}. Using literature PCUs instead "
            f"of these gave {vr.pct(pcu_h['literature_vs_naive_pct'])} delay versus naive counting, while calibrated PCUs gave "
            f"{vr.pct(pcu_h['calibrated_vs_naive_pct'], 2)}. So uncalibrated constants can mislead Webster's method. The headway calibrator "
            "for live video exists as a module but is not yet connected to the live pipeline.",
        )

        _qa(
            "Q13: 'What is the exact operational difference between Gap-Out and Max-Out?'",
            "<b>Answer:</b> <b>Gap-out</b> is for efficiency: if no flowing vehicle has been seen on the active approach for the gap threshold "
            f"({act_gap:g} s in <code>AdaptiveActuator</code>; {p2.vehicle_extension_s:g} s vehicle extension in the dual ring), the queue has "
            "cleared and green ends early. <b>Max-out</b> is for fairness: with steady arrivals gap-out never happens, so green ends at the "
            f"maximum ({config.MAX_GREEN:g} s in the actuator; per-phase maxima in the dual ring, e.g. {p2.max_green_s:g} s for Phase 2) when "
            "a conflicting call is waiting. In the actuator, max-out is checked before the dilemma-zone extension so the extension cannot "
            "exceed max green.",
        )

        _qa(
            "Q14: 'How does your system prevent arterial gridlock from downstream queue spillback?'",
            "<b>Answer:</b> Only partly. In the oversaturated regime the optimiser locks the cycle at its maximum, gives the bottleneck "
            "phase the remaining green and meters the other phases with short greens, which limits how much traffic is pushed into the "
            "junction. The corridor coordinator can shift an offset earlier to clear a standing queue before the platoon arrives. "
            "The project does not measure downstream link storage, so it cannot hold traffic upstream based on a full downstream link; "
            "that is future work.",
        )

        _qa(
            "Q15: 'Why fine-tune YOLO rather than using pretrained COCO weights?'",
            "<b>Answer:</b> COCO has 80 general categories and no auto-rickshaw, van or tractor classes, and its images are mostly not "
            "high-angle traffic-camera views. On the test split "
            f"({cnt['images']} images, {cnt['gt_boxes']:,} boxes), the fine-tuned YOLOv8n reaches mAP@0.5 {det['finetuned_map50_7cls']:.3f} "
            f"over all {n_cls} classes. A fair comparison is only possible on the {len(det['fair_classes'])} classes both models share "
            f"({fair_cls}): there COCO YOLOv8n scores mAP@0.5 {det['coco_map50_4cls']:.3f} and the fine-tuned model "
            f"{det['finetuned_map50_4cls']:.3f} ({det['delta_map50_4cls']:+.3f}); at mAP@0.5:0.95 the figures are "
            f"{det['coco_map50_95_4cls']:.3f} and {det['finetuned_map50_95_4cls']:.3f}.",
        )
        story.append(Spacer(1, 14))

        # ======================================================================
        # 7. SECTION 5: NOMENCLATURE
        # ======================================================================
        story.append(Paragraph("5. Mathematical Nomenclature & Parameter Reference Table", S["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=8))

        nom_intro = (
            "The following table defines the symbols, units and default values used in the code. Defaults are read from the "
            "modules listed when this document is built."
        )
        story.append(Paragraph(nom_intro, S["AcademicBody"]))

        nom_head = [
            Paragraph("<b>Symbol</b>", S["AcademicTableHead"]),
            Paragraph("<b>Parameter Description</b>", S["AcademicTableHead"]),
            Paragraph("<b>Standard Unit</b>", S["AcademicTableHead"]),
            Paragraph("<b>Default / Range</b>", S["AcademicTableHead"]),
            Paragraph("<b>Governing Equation / Module</b>", S["AcademicTableHead"]),
        ]
        nom_data = [
            nom_head,
            _row("<i>C</i><sub>0</sub>", "Webster cycle length", "Seconds (s)",
                 f"{config.MIN_CYCLE:g} s &ndash; {config.MAX_CYCLE:g} s",
                 "<i>C</i><sub>0</sub> = (1.5<i>L</i>+5)/(1-<i>Y</i>)"),
            _row("<i>L</i>", "Total lost time per cycle", "Seconds (s)",
                 f"{config.LOST_TIME_PER_PHASE:g} s per phase",
                 "Sum over phases (src/config.py)"),
            _row("<i>q<sub>i</sub></i>", "Arrival flow on phase <i>i</i>", "PCU / hour", "From CV queue estimates",
                 "<i>q<sub>i</sub></i> = &sum; <i>N<sub>c</sub></i> &times; <i>w<sub>c</sub></i>"),
            _row("<i>s<sub>i</sub></i>", "Saturation flow on phase <i>i</i>", "PCU / h / lane",
                 f"{config.SATURATION_FLOW:,.0f} (HCM base)",
                 "<i>s</i> = 3600 / &macr;<i>h</i> (calibrator module)"),
            _row("<i>Y</i>", "Sum of critical flow ratios", "Dimensionless",
                 f"Regime limits {dro.regime1_threshold:g}, {dro.regime2_threshold:g}",
                 "<i>Y</i> = &sum; (<i>q<sub>i</sub></i> / <i>s<sub>i</sub></i>)"),
            _row("&Delta;<i>t</i><sub>gap</sub>", "Gap-out threshold", "Seconds (s)",
                 f"{act_gap:g} s (actuator), {p2.vehicle_extension_s:g} s (dual ring)",
                 "Headway threshold"),
            _row("<i>g</i><sub>min</sub>, <i>g</i><sub>max</sub>", "Minimum &amp; maximum green", "Seconds (s)",
                 f"{config.MIN_GREEN:g} s, {config.MAX_GREEN:g} s",
                 "src/config.py (actuator, Webster)"),
            _row("<i>a</i>", "Comfortable deceleration", "m / s<sup>2</sup>",
                 f"{clr_mod.COMFORT_DECEL_MPS2:g} m/s<sup>2</sup>", "ITE yellow interval"),
            _row("<i>t</i><sub>r</sub>", "Perception-reaction time", "Seconds (s)",
                 f"{clr_mod.REACTION_TIME_S:g} s", "ITE yellow interval"),
            _row("&sigma;<sub>a</sub>", "Kalman process noise (acceleration)", "m / s<sup>2</sup>",
                 f"{kf_sigma_a:g}", "src/analysis/kalman.py"),
            _row("<i>F</i>", "Robertson smoothing factor", "Dimensionless",
                 f"{F_txt} (corridor links)", "<i>F</i> = 1 / (1 + &alpha;&beta;<i>T</i>)"),
            _row("&theta;<sub><i>k</i></sub>", "Coordination offset", "Seconds (s)",
                 f"0 &ndash; {cor['cycle_s']:g}", "&theta; = (<i>D</i> / <i>V</i><sub>prog</sub>) mod <i>C</i>"),
        ]

        nom_table = Table(nom_data, colWidths=[65, 145, 75, 75, 144])
        nom_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#444444")),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(nom_table)
        story.append(Spacer(1, 14))

        # ======================================================================
        # 8. CONCLUSION & DATA PROVENANCE
        # ======================================================================
        story.append(Paragraph("6. Conclusion & Data Provenance", S["AcademicH1"]))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=2, spaceAfter=8))

        ppo_concl = (
            " ".join(f"For {name}, the data show {_rl_short(name)}." for name in ppo_names)
            if ppo_names else ""
        )
        conclusion_p = (
            "OptiFlow ITS combines computer vision with established traffic-engineering methods rather than relying on raw box "
            "counts. It joins ByteTrack tracking, a ground-plane Kalman filter, a 4-point homography, PCU weighting, Webster timing, "
            "regime switching near capacity, actuated control with ITE clearance, a NEMA-style dual ring, a software watchdog and "
            "green-wave corridor coordination. The measured results are mixed and reported as such: fine-tuning improved detection "
            f"(mAP@0.5 {det['coco_map50_4cls']:.3f} to {det['finetuned_map50_4cls']:.3f} on the shared classes); green-wave offsets cut "
            f"progressed-direction travel time by {cor['travel_time_reduction_pct']:.1f}% in SUMO; literature PCU factors made delay worse "
            f"({vr.pct(pcu_h['literature_vs_naive_pct'])}) until they were calibrated. {ppo_concl} "
            "This is an academic prototype evaluated on a dataset and in simulation; it has not been field-tested."
        )
        story.append(Paragraph(conclusion_p, S["AcademicBody"]))
        story.append(Spacer(1, 8))

        cert_data = [
            [
                Paragraph("<b>Results Source:</b>", S["AcademicTableCell"]),
                Paragraph("reports/results_summary.json, read at build time via src/reports/verified_results.py", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>Reference Methods &amp; Standards:</b>", S["AcademicTableCell"]),
                Paragraph("Webster (1958) · ITE clearance intervals · MUTCD minimum yellow · NEMA TS 2 dual-ring structure · "
                          "HCM base saturation flow · Robertson (1969)", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>PCU Factors:</b>", S["AcademicTableCell"]),
                Paragraph("Literature values, not verified against the IRC:106-1990 text (see src/config.py)", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>Status:</b>", S["AcademicTableCell"]),
                Paragraph("University research prototype. Not certified by a licensed engineer and not field-tested.", S["AcademicTableCell"]),
            ],
            [
                Paragraph("<b>Document Compilation:</b>", S["AcademicTableCell"]),
                Paragraph("ReportLab vector PDF, generated by src/reports/generate_algorithmic_defense_pdf.py", S["AcademicTableCell"]),
            ],
        ]
        cert_table = Table(cert_data, colWidths=[160, 344])
        cert_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F6F6F6")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
            ("BOX", (0, 0), (-1, -1), 1.0, colors.black),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(cert_table)

        # Build document using NumberedCanvas
        doc.build(story, canvasmaker=NumberedCanvas)
        return self.output_path


def main() -> None:
    builder = AlgorithmicDefenseReportBuilder()
    pdf_path = builder.build_pdf()
    print(f"Successfully generated Algorithmic Defense Whitepaper PDF at: {pdf_path}")


if __name__ == "__main__":
    main()
