"""Engineering Thesis and Technical Whitepaper PDF Compilation Engine.

Compiles a formal academic thesis document covering the OptiFlow project:
- Computer vision: fine-tuned YOLOv8n, ByteTrack, 4-point IPM homography,
  4-state constant-velocity Kalman speed estimation
- Traffic engineering: Webster (1958) timing, PCU weighting (literature vs
  SUMO-calibrated factors), ITE clearance intervals, actuated control
- NEMA TS2 dual-ring 8-phase barrier state machine and preemption
- Reinforcement learning in SUMO, evaluated on paired seeds
- Threaded frame ingestion and fail-safe watchdog
- Arterial green-wave coordination (SUMO corridor experiment)
- Viva question bank

Every result figure is read at generation time from
``src.reports.verified_results`` (which reads reports/results_summary.json),
so the document cannot quote a number no experiment produced.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, List, Optional, Sequence

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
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
from src.reports import verified_results as vr
from src.reports.fonts import register_unicode_fonts  # noqa: E402

register_unicode_fonts()  # Greek symbols (α, θ, σ) need TrueType fonts


logger = logging.getLogger(__name__)

# Output paths
REPORTS_DIR = config.ROOT / "reports"
DEFAULT_THESIS_PDF_PATH = REPORTS_DIR / "OptiFlow_Master_Engineering_Thesis.pdf"

PCU_CLASSES = ("car", "motorcycle", "autorickshaw", "bus", "truck")


# ---------------------------------------------------------------------------
# Data-driven text helpers (all numbers come from verified_results)
# ---------------------------------------------------------------------------
def _ci_verdict(ci: Sequence[float], less: str, more: str, none: str) -> str:
    """Verdict from a 95% CI of a *reduction* (positive = improvement)."""
    lo, hi = ci
    if lo > 0:
        return less
    if hi < 0:
        return more
    return none


def _rl_controllers(scenario: str) -> List[str]:
    return list(vr.rl_paired()[scenario].keys())


def _rl_sentences() -> List[str]:
    return [vr.rl_sentence(c, s) for s in vr.rl_paired() for c in vr.rl_paired()[s]]


def _rl_overall_summary() -> str:
    """One paragraph on the learned policy, correct whichever way the data goes."""
    paired = vr.rl_paired()
    scenarios = list(paired.keys())
    ppo_names = sorted({c for s in scenarios for c in paired[s] if c.startswith("PPO")})
    if not ppo_names:
        return "No learned-policy result is present in the results summary."
    parts = []
    for name in ppo_names:
        better = [s for s in scenarios if name in paired[s] and paired[s][name]["ci95_abs"][0] > 0]
        worse = [s for s in scenarios if name in paired[s] and paired[s][name]["ci95_abs"][1] < 0]
        tested = [s for s in scenarios if name in paired[s]]
        if better and len(better) == len(tested):
            parts.append(f"{name} had significantly lower delay than Fixed-Time in every tested demand regime "
                         f"({', '.join(tested)}).")
        elif worse and len(worse) == len(tested):
            parts.append(f"{name} had significantly higher delay than Fixed-Time in every tested demand regime "
                         f"({', '.join(tested)}); it did not learn a policy that outperforms the fixed plan.")
        else:
            desc = []
            if better:
                desc.append(f"lower delay in {', '.join(better)}")
            if worse:
                desc.append(f"higher delay in {', '.join(worse)}")
            rest = [s for s in tested if s not in better and s not in worse]
            if rest:
                desc.append(f"no significant difference in {', '.join(rest)}")
            parts.append(f"{name} gave mixed results against Fixed-Time: {'; '.join(desc)}.")
    return " ".join(parts)


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas to dynamically compute and stamp total page count (Page X of Y)."""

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
        # Suppress header and footer on cover page (Page 1)
        if self._pageNumber == 1:
            return

        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#475569"))

        # Running Top Header
        self.drawString(54, 755, "OPTIFLOW ITS · ENGINEERING THESIS & ARCHITECTURE WHITEPAPER")
        self.drawRightString(612 - 54, 755, "NEMA TS2 & RL IN SUMO")
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.6)
        self.line(54, 748, 612 - 54, 748)

        # Running Bottom Footer
        self.setFont("Helvetica", 8)
        self.drawString(54, 38, "UNIVERSITY AI COURSE PROJECT · RESULTS READ FROM reports/results_summary.json")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(612 - 54, 38, page_str)
        self.line(54, 48, 612 - 54, 48)

        self.restoreState()


class MasterThesisReportGenerator:
    """Compiles the complete Engineering Thesis PDF."""

    def __init__(self, output_path: Optional[Path] = None) -> None:
        self.output_path = output_path or DEFAULT_THESIS_PDF_PATH
        self.styles = getSampleStyleSheet()
        self._init_custom_styles()

    def _init_custom_styles(self) -> None:
        """Configures typography, colors, and leading."""
        self.c_primary = colors.HexColor("#0a192f")     # Deep Executive Navy
        self.c_secondary = colors.HexColor("#0284c7")   # Deep Tech Cyan
        self.c_accent = colors.HexColor("#0f766e")      # Dark Teal
        self.c_text = colors.HexColor("#1e293b")        # Dark Slate Charcoal
        self.c_muted = colors.HexColor("#64748b")       # Muted Slate
        self.c_border = colors.HexColor("#cbd5e1")      # Light Border
        self.c_bg_light = colors.HexColor("#f8fafc")    # Off-white card surface

        # Headings
        self.styles.add(ParagraphStyle(
            "CoverTitle",
            parent=self.styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=32,
            textColor=self.c_primary,
            alignment=TA_LEFT,
        ))
        self.styles.add(ParagraphStyle(
            "CoverSubtitle",
            parent=self.styles["Normal"],
            fontName="Helvetica",
            fontSize=13,
            leading=18,
            textColor=self.c_secondary,
            alignment=TA_LEFT,
        ))
        self.styles.add(ParagraphStyle(
            "ChapterHeading",
            parent=self.styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=self.c_primary,
            spaceBefore=14,
            spaceAfter=6,
            keepWithNext=True,
        ))
        self.styles.add(ParagraphStyle(
            "SectionHeading",
            parent=self.styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=self.c_secondary,
            spaceBefore=10,
            spaceAfter=4,
            keepWithNext=True,
        ))
        self.styles.add(ParagraphStyle(
            "BodyJustified",
            parent=self.styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=self.c_text,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ))
        self.styles.add(ParagraphStyle(
            "CalloutBox",
            parent=self.styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9,
            leading=13,
            textColor=self.c_primary,
            backColor=colors.HexColor("#f1f5f9"),
            borderColor=self.c_secondary,
            borderWidth=1,
            borderPadding=8,
            spaceBefore=6,
            spaceAfter=8,
        ))
        self.styles.add(ParagraphStyle(
            "EquationBox",
            parent=self.styles["Normal"],
            fontName="Courier-Bold",
            fontSize=10,
            leading=14,
            textColor=self.c_primary,
            alignment=TA_CENTER,
            backColor=colors.HexColor("#f8fafc"),
            borderColor=self.c_border,
            borderWidth=0.8,
            borderPadding=6,
            spaceBefore=6,
            spaceAfter=6,
        ))
        self.styles.add(ParagraphStyle(
            "TableText",
            parent=self.styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=self.c_text,
        ))
        self.styles.add(ParagraphStyle(
            "TableHeader",
            parent=self.styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.white,
            alignment=TA_CENTER,
        ))

    # ------------------------------------------------------------------ helpers
    def _p(self, text: str, style: str = "TableText") -> Paragraph:
        return Paragraph(text, self.styles[style])

    def _data_table(self, rows: List[List[Any]], col_widths: List[float]) -> Table:
        t = Table(rows, colWidths=col_widths)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), self.c_primary),
            ("BOX", (0, 0), (-1, -1), 1, self.c_border),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, self.c_border),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        return t

    def generate(self) -> Path:
        """Assembles all chapters and generates the PDF document."""
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        doc = SimpleDocTemplate(
            str(self.output_path),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54,
        )

        story: List[Any] = []

        # Build Document Sections
        self._build_cover_page(story)
        self._build_executive_abstract(story)
        self._build_table_of_contents(story)
        self._build_chapter_1_introduction(story)
        self._build_chapter_2_computer_vision_kinematics(story)
        self._build_chapter_3_traffic_engineering_mathematics(story)
        self._build_chapter_4_nema_ts2_dual_ring(story)
        self._build_chapter_5_reinforcement_learning(story)
        self._build_chapter_6_streaming_architecture(story)
        self._build_chapter_7_corridor_coordination(story)
        self._build_chapter_8_benchmarks_and_results(story)
        self._build_chapter_9_examiner_defense_matrix(story)
        self._build_chapter_10_conclusion_and_codebase(story)

        doc.build(story, canvasmaker=NumberedCanvas)
        logger.info(f"Thesis PDF generated successfully: {self.output_path}")
        return self.output_path

    def _build_cover_page(self, story: List[Any]) -> None:
        """Constructs a formal academic cover page."""
        story.append(Spacer(1, 40))
        story.append(Paragraph("OPTIFLOW ITS: VISION-BASED TRAFFIC SIGNAL TIMING AND COORDINATION", self.styles["CoverTitle"]))
        story.append(Spacer(1, 10))
        story.append(Paragraph(
            "Computer Vision, PCU-Weighted Webster Timing, a NEMA TS2 Dual-Ring Controller, Reinforcement Learning "
            "and Arterial Green-Wave Coordination, Evaluated in Eclipse SUMO",
            self.styles["CoverSubtitle"]
        ))
        story.append(Spacer(1, 20))
        story.append(HRFlowable(width="100%", thickness=3, color=self.c_secondary, spaceBefore=4, spaceAfter=20))

        # Metadata Block
        meta_table = [
            [self._p("<b>Author:</b>"), self._p("Zubair Ilyas")],
            [self._p("<b>Academic Degree:</b>"), self._p("Bachelor of Science in Computer Science / Artificial Intelligence (5th Semester)")],
            [self._p("<b>Course / Specialization:</b>"), self._p("Artificial Intelligence, Intelligent Transportation Systems (ITS)")],
            [self._p("<b>Reference Methods:</b>"), self._p("NEMA TS2 ring/barrier convention, HCM base saturation flow, Webster (1958), ITE clearance formulas, Robertson (1969) platoon dispersion")],
            [self._p("<b>Simulation Engine:</b>"), self._p("Eclipse SUMO (Simulation of Urban MObility) via TraCI")],
            [self._p("<b>Computer Vision Architecture:</b>"), self._p("Fine-tuned Ultralytics YOLOv8n + ByteTrack + 4-point IPM homography + 4-state constant-velocity Kalman speed filter")],
            [self._p("<b>Results Source:</b>"), self._p("reports/results_summary.json, read when this PDF is generated")],
            [self._p("<b>Date:</b>"), self._p("November 2026")],
        ]
        t = Table(meta_table, colWidths=[160, 344])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BACKGROUND", (0, 0), (-1, -1), self.c_bg_light),
            ("BOX", (0, 0), (-1, -1), 1, self.c_border),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ]))
        story.append(t)
        story.append(Spacer(1, 30))

        scope_text = (
            "<b>SCOPE AND DATA PROVENANCE:</b><br/>"
            "This document describes the design of the OptiFlow traffic-signal project and reports its experimental results. "
            "Detection and counting results come from a held-out image test split; all signal-control results come from "
            "Eclipse SUMO micro-simulation with paired random seeds. The system has not been tested on a live intersection. "
            "Every result figure is read from reports/results_summary.json at the moment this PDF is generated, and "
            "the code and experiment scripts that produce those figures are in the repository."
        )
        story.append(Paragraph(scope_text, self.styles["CalloutBox"]))
        story.append(PageBreak())

    def _build_executive_abstract(self, story: List[Any]) -> None:
        """Constructs the executive abstract and key contribution bullet points."""
        story.append(Paragraph("Executive Abstract", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        det = vr.detection()
        cnt = vr.counting()
        ph = vr.pcu_headline()
        cor = vr.corridor_headline()

        abstract_text = (
            "Most signalized intersections run fixed-time plans that cannot react to changing demand, and mixed traffic "
            "(motorcycles, auto-rickshaws, buses, trucks) makes a plain vehicle count a poor measure of load. This project, "
            "<b>OptiFlow ITS</b>, builds a vision-to-signal pipeline and evaluates each stage separately.<br/><br/>"
            "The pipeline has five parts: (1) a YOLOv8n detector fine-tuned on 7 vehicle classes with ByteTrack tracking; "
            "(2) a 4-point inverse perspective mapping (IPM) homography plus a 4-state constant-velocity Kalman filter that "
            "estimates vehicle speed in ground metres and separates stopped queues from moving traffic; (3) Webster "
            "signal timing on Passenger Car Unit (PCU) weighted flows; (4) a NEMA TS2 dual-ring 8-phase controller with ITE "
            "clearance intervals and emergency preemption; and (5) a three-junction arterial green-wave coordinator.<br/><br/>"
            f"<b>Measured results.</b> On a test split of {cnt['images']} images the fine-tuned detector reaches "
            f"mAP@0.5 {det['finetuned_map50_7cls']:.3f} over 7 classes; on the {len(det['fair_classes'])} classes it shares "
            f"with the COCO model, mAP@0.5 rises from {det['coco_map50_4cls']:.3f} to {det['finetuned_map50_4cls']:.3f}. "
            f"Per-image counts have MAE {cnt['mae']:.3f} and R² {cnt['r2']:.3f}. "
            f"In SUMO, a Webster plan using literature PCU factors gave {vr.pct(ph['literature_vs_naive_pct'])} delay "
            f"relative to naive counting on mixed traffic, while a plan using SUMO-calibrated factors gave "
            f"{vr.pct(ph['calibrated_vs_naive_pct'])}: PCU weighting only helps when the factors match local discharge "
            f"behaviour. On the corridor, green-wave offsets changed progressed-direction travel time by "
            f"{vr.pct(-cor['travel_time_reduction_pct'])} and stops by {vr.pct(-cor['stops_reduction_pct'])} against "
            f"simultaneous offsets (v/c {cor['design_v_over_c']:.2f}, {cor['n_seeds']} paired seeds). "
            f"For reinforcement learning: {_rl_overall_summary()}"
        )
        story.append(Paragraph(abstract_text, self.styles["BodyJustified"]))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Key Technical Contributions", self.styles["SectionHeading"]))
        contributions = [
            "<b>1. Metric perception:</b> Vehicle positions are projected to ground metres through an IPM homography and "
            "filtered with a constant-velocity Kalman filter, so speed is not distorted by perspective.",
            "<b>2. An honest PCU finding:</b> Literature PCU factors made the Webster plan worse in SUMO; factors calibrated "
            "from simulated discharge headways matched naive counting. The value of PCU weighting depends on calibration.",
            "<b>3. NEMA TS2 dual-ring controller:</b> 8 phases, two rings, barrier synchronisation, and preemption that "
            "uses each phase's configured ITE yellow and all-red intervals.",
            "<b>4. Corrected RL evaluation:</b> Controllers are compared on paired seeds with a delay metric that counts "
            "every generated vehicle, including unfinished ones.",
            "<b>5. Green-wave coordination:</b> Offsets theta = (d/v) mod C on a SUMO arterial, evaluated against "
            "simultaneous and random offsets with 95% confidence intervals.",
        ]
        for c in contributions:
            story.append(Paragraph(f"• {c}", self.styles["BodyJustified"]))

        story.append(PageBreak())

    def _build_table_of_contents(self, story: List[Any]) -> None:
        """Constructs a Table of Contents."""
        story.append(Paragraph("Table of Contents", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=12))

        toc_items = [
            ("Chapter 1: Problem Statement", "1"),
            ("   1.1 Limitations of Fixed-Time Controllers", ""),
            ("   1.2 Limitations of Point Detectors", ""),
            ("   1.3 Common Gaps in RL Traffic-Control Studies", ""),
            ("Chapter 2: Computer Vision & Trajectory Kinematics", "2"),
            ("   2.1 Object Detection & Tracking (YOLOv8n + ByteTrack)", ""),
            ("   2.2 Inverse Perspective Mapping (4-Point Homography)", ""),
            ("   2.3 Kalman Speed Estimation & Stopped-Queue Segregation", ""),
            ("Chapter 3: Traffic Engineering Foundations", "3"),
            ("   3.1 Webster's Minimum-Delay Cycle Length (1958)", ""),
            ("   3.2 Passenger Car Units: Literature vs SUMO-Calibrated Factors", ""),
            ("   3.3 Clearance Intervals & Dilemma-Zone Extension", ""),
            ("Chapter 4: NEMA TS2 Dual-Ring 8-Phase Barrier Architecture", "4"),
            ("   4.1 The Dual-Ring Barrier State Machine", ""),
            ("   4.2 Concurrent Compatibility & Protected Left Turns", ""),
            ("   4.3 Gap-Out, Max-Out & Preemption", ""),
            ("Chapter 5: Reinforcement Learning in SUMO", "5"),
            ("   5.1 SUMO Environment: State, Action, Reward", ""),
            ("   5.2 Safety Mask in the NEMA Studio Agent", ""),
            ("   5.3 Training & Evaluation Protocol", ""),
            ("Chapter 6: Streaming & Fail-Safe Architecture", "6"),
            ("   6.1 Socket Buffer Lag", ""),
            ("   6.2 Threaded Frame Reader & Single-Slot Buffer", ""),
            ("   6.3 Reconnect & Fail-Safe Watchdog", ""),
            ("Chapter 7: Arterial Corridor Green-Wave Coordination", "7"),
            ("   7.1 Robertson's Platoon Dispersion Model (1969)", ""),
            ("   7.2 Progression Offsets & Common Cycle", ""),
            ("   7.3 Queue-Clearance Offset Adjustment", ""),
            ("Chapter 8: Experimental Results", "8"),
            ("   8.1 Summary of Verified Results", ""),
            ("   8.2 Reinforcement Learning vs Fixed-Time", ""),
            ("   8.3 Limitations", ""),
            ("Chapter 9: Viva Question Bank", "9"),
            ("Chapter 10: Conclusion, Codebase & Future Work", "10"),
        ]

        toc_data = []
        for title, ch in toc_items:
            is_sub = title.startswith("   ")
            style = self.styles["TableText"] if not is_sub else ParagraphStyle(
                "TOCSub", parent=self.styles["TableText"], textColor=self.c_muted, fontName="Helvetica-Oblique"
            )
            toc_data.append([Paragraph(title, style), Paragraph(f"<b>{ch}</b>", self.styles["TableText"])])

        t_toc = Table(toc_data, colWidths=[430, 74])
        t_toc.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#f1f5f9")),
        ]))
        story.append(t_toc)
        story.append(PageBreak())

    def _build_chapter_1_introduction(self, story: List[Any]) -> None:
        """Chapter 1: Problem Statement."""
        story.append(Paragraph("Chapter 1: Problem Statement", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        story.append(Paragraph("1.1 Limitations of Fixed-Time Controllers", self.styles["SectionHeading"]))
        c1_1 = (
            "Many signalized intersections run fixed-time split plans computed from past volume surveys. A fixed plan works "
            "when flows are predictable and balanced, but it cannot react when demand changes: green time continues to go to "
            "empty approaches while the congested approach queues, and long queues can spill back into upstream junctions."
        )
        story.append(Paragraph(c1_1, self.styles["BodyJustified"]))

        story.append(Paragraph("1.2 Limitations of Point Detectors", self.styles["SectionHeading"]))
        c1_2 = (
            "Adaptive systems such as SCATS and SCOOT typically rely on inductive loops cut into the pavement. A loop is a "
            "point presence sensor: it reports that a vehicle is over the coil, but not the queue length behind it, the vehicle "
            "class, or the approach speed. Loops are also physically exposed to pavement damage and road works. A camera can "
            "in principle supply all three quantities, which motivates the vision pipeline in this project."
        )
        story.append(Paragraph(c1_2, self.styles["BodyJustified"]))

        story.append(Paragraph("1.3 Common Gaps in RL Traffic-Control Studies", self.styles["SectionHeading"]))
        c1_3 = (
            "Reinforcement learning (DQN, PPO) is widely studied for signal control. Three gaps recur and shape this project:<br/>"
            "1. <b>Safety constraints:</b> real signals must respect minimum green, yellow change and all-red clearance "
            "intervals. In OptiFlow these are enforced by the environment or controller, not left to the learned policy.<br/>"
            "2. <b>Vehicle counting:</b> treating every detected box as one vehicle ignores that a bus and a motorcycle "
            "discharge at very different rates. Chapter 3 tests whether PCU weighting actually fixes this.<br/>"
            "3. <b>Evaluation:</b> results depend heavily on the delay metric and on seed pairing. Chapter 5 describes a "
            "metric bug found in this project's own earlier evaluator and how it was corrected."
        )
        story.append(Paragraph(c1_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_2_computer_vision_kinematics(self, story: List[Any]) -> None:
        """Chapter 2: Computer Vision, Homography IPM, and Kinematics."""
        story.append(Paragraph("Chapter 2: Computer Vision & Trajectory Kinematics", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        det = vr.detection()
        story.append(Paragraph("2.1 Object Detection & Tracking (YOLOv8n + ByteTrack)", self.styles["SectionHeading"]))
        c2_1 = (
            "OptiFlow uses an Ultralytics YOLOv8 nano model fine-tuned on 7 vehicle classes: car, motorcycle, "
            "autorickshaw, van, tractor, bus and truck. On the held-out test split it reaches mAP@0.5 "
            f"{det['finetuned_map50_7cls']:.3f} and mAP@0.5:0.95 {det['finetuned_map50_95_7cls']:.3f}. Because the COCO "
            f"model does not have all 7 classes, the fair comparison uses the {len(det['fair_classes'])} shared classes "
            f"({', '.join(det['fair_classes'])}): mAP@0.5 goes from {det['coco_map50_4cls']:.3f} (COCO YOLOv8n) to "
            f"{det['finetuned_map50_4cls']:.3f} (fine-tuned), a gain of {det['delta_map50_4cls']:+.3f}.<br/>"
            "Identities across frames come from ByteTrack, called through Ultralytics (tracker=\"bytetrack.yaml\"). "
            "ByteTrack also associates low-confidence detections with existing tracks, which reduces identity switches "
            "during short occlusions; it uses its own internal Kalman filter for bounding-box motion."
        )
        story.append(Paragraph(c2_1, self.styles["BodyJustified"]))

        story.append(Paragraph("2.2 Inverse Perspective Mapping (4-Point Homography)", self.styles["SectionHeading"]))
        c2_2 = (
            "CCTV cameras view the road obliquely, so a fixed number of pixels covers much more road far from the camera "
            "than near it. OptiFlow maps image points to a top-down ground plane with a homography H computed by "
            "cv2.getPerspectiveTransform from 4 image/ground point pairs:"
        )
        story.append(Paragraph(c2_2, self.styles["BodyJustified"]))

        eq_homography = "[x, y, w]^T = H · [u, v, 1]^T ,   (X, Y) = (x / w, y / w)   [H: 3 x 3]"
        story.append(Paragraph("<b>Perspective Homography Equation:</b><br/>" + eq_homography, self.styles["EquationBox"]))

        c2_2_desc = (
            "The bottom-centre of each bounding box (the road contact point) is projected through H. Per-approach point "
            "pairs can be configured in src/analysis/ipm_calibration.py; the Studio 01 video page has a calibration "
            "panel for four surveyed road points; without it a heuristic default plane is used and metric distances are "
            "approximate. The ground-plane accuracy on real footage has not been measured."
        )
        story.append(Paragraph(c2_2_desc, self.styles["BodyJustified"]))

        story.append(Paragraph("2.3 Kalman Speed Estimation & Stopped-Queue Segregation", self.styles["SectionHeading"]))
        c2_3 = (
            "Speed is estimated in src/analysis/kalman.py with a 4-state constant-velocity Kalman filter over "
            "[X, Y, Vx, Vy] in ground metres, using white-noise-acceleration process noise. Measurements are the "
            "homography-projected contact points. An earlier version used a flat pixel-to-metre scale; in a unit test it "
            "read a 36 km/h car as 7.4 km/h far from the camera and 22.9 km/h near it, whereas the homography plus Kalman "
            "filter reads 36.0 km/h at both distances.<br/>"
            "Each track is then classified: <b>halted</b> below 5 km/h (held for a short hold time) and counted in the "
            "standing queue; <b>flowing</b> at or above 15 km/h; and <b>creeping</b> in between."
        )
        story.append(Paragraph(c2_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_3_traffic_engineering_mathematics(self, story: List[Any]) -> None:
        """Chapter 3: Traffic Engineering Standards & Mathematics."""
        story.append(Paragraph("Chapter 3: Traffic Engineering Foundations", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        story.append(Paragraph("3.1 Webster's Minimum-Delay Cycle Length (1958)", self.styles["SectionHeading"]))
        c3_1 = (
            "Webster's 1958 formulation relates intersection delay to the total lost time L and the sum of critical flow "
            "ratios Y. The cycle length that approximately minimises delay is:"
        )
        story.append(Paragraph(c3_1, self.styles["BodyJustified"]))

        story.append(Paragraph("<b>Webster's Optimum Cycle Formula:</b><br/>C0 = (1.5 L + 5) / (1 - Y)", self.styles["EquationBox"]))

        c3_1_terms = (
            "Where:<br/>"
            f"• L = total lost time per cycle ({config.LOST_TIME_PER_PHASE:.0f} s per phase in src/config.py).<br/>"
            "• Y = sum of q_i / s_i, the critical flow ratios of all stages.<br/>"
            "• q_i = arrival flow (PCU/h); s_i = saturation flow "
            f"({config.SATURATION_FLOW:.0f} PCU/h/lane, the HCM base value).<br/>"
            "Effective green is split in proportion to flow ratios: g_i = (C0 - L) · y_i / Y, then clamped to "
            f"[{config.MIN_GREEN:.0f}, {config.MAX_GREEN:.0f}] s, with the cycle clamped to "
            f"[{config.MIN_CYCLE:.0f}, {config.MAX_CYCLE:.0f}] s. Delay is estimated with Webster's uniform plus "
            "overflow delay model. Because the formula diverges as Y approaches 1, a three-regime optimiser uses Webster "
            "for Y &lt; 0.85, capacity equalisation for 0.85 &lt;= Y &lt; 0.95, and a fixed maximum cycle (120 s) with "
            "bottleneck gating for Y &gt;= 0.95."
        )
        story.append(Paragraph(c3_1_terms, self.styles["BodyJustified"]))

        ph = vr.pcu_headline()
        pcu_all = vr.pcu()
        cal = pcu_all["calibration"]
        mixed = pcu_all["scenarios"]["mixed"]["delay_vs_naive"]
        lit, calp = mixed["pcu_literature"], mixed["pcu_calibrated"]

        story.append(Paragraph("3.2 Passenger Car Units: Literature vs SUMO-Calibrated Factors", self.styles["SectionHeading"]))
        c3_2 = (
            "Heterogeneous traffic is commonly normalised into Passenger Car Units (PCU). src/config.py holds literature "
            "PCU values used for Indian mixed traffic; they are marked in the code as not verified against the original "
            "standard's text. Rather than assume these factors are right, the project measured what they do. Each class "
            "was discharged alone from a queue in SUMO after a long red, and the saturation headway was measured "
            f"({cal['method']}). The effective PCU of a class is its headway divided by the car headway:"
        )
        story.append(Paragraph(c3_2, self.styles["BodyJustified"]))

        pcu_table = [[self._p(h, "TableHeader") for h in (
            "Vehicle Class", "Literature PCU (config)", "SUMO Saturation Headway", "Effective PCU (SUMO)")]]
        for cls in PCU_CLASSES:
            pcu_table.append([
                self._p(cls.capitalize()),
                self._p(f"{ph['literature_pcu'][cls]:.1f}"),
                self._p(f"{cal['saturation_headway_s'][cls]:.2f} s"),
                self._p(f"<b>{ph['effective_pcu'][cls]:.2f}</b>"),
            ])
        story.append(self._data_table(pcu_table, [110, 130, 134, 130]))
        story.append(Spacer(1, 8))

        lit_verdict = _ci_verdict(lit["ci95_abs"], "significantly less delay", "significantly more delay",
                                  "no significant difference in delay")
        cal_verdict = _ci_verdict(calp["ci95_abs"], "significantly less delay", "significantly more delay",
                                  "no significant difference in delay")
        c3_2_result = (
            f"The calibrated car saturation flow is about {ph['saturation_flow_veh_h_lane']:.0f} veh/h/lane. "
            f"Three Webster plans were then run on the same mixed traffic with {lit['n_seeds']} paired seeds: naive counts, "
            "literature PCU, and calibrated PCU. Against naive counting (mean delay "
            f"{lit['naive_mean_s']:.1f} s/veh), the literature-PCU plan averaged {lit['treatment_mean_s']:.1f} s/veh "
            f"({vr.pct(ph['literature_vs_naive_pct'])}, 95% CI of the reduction [{lit['ci95_abs'][0]:.2f}, "
            f"{lit['ci95_abs'][1]:.2f}] s): {lit_verdict}. The calibrated-PCU plan averaged "
            f"{calp['treatment_mean_s']:.1f} s/veh ({vr.pct(ph['calibrated_vs_naive_pct'], 2)}, CI "
            f"[{calp['ci95_abs'][0]:.2f}, {calp['ci95_abs'][1]:.2f}] s): {cal_verdict}.<br/>"
            "<b>Contribution:</b> literature factors over-weight heavy vehicles relative to how they discharge in this "
            "simulator, which shifts green time to the wrong approach. PCU weighting is only useful when the factors are "
            "calibrated to local discharge behaviour; with uncalibrated factors it can be worse than not weighting at all. "
            "The calibration was done in SUMO, so field use would need headways measured on the real approach."
        )
        story.append(Paragraph(c3_2_result, self.styles["BodyJustified"]))

        clr = vr.clearance()
        story.append(Paragraph("3.3 Clearance Intervals & Dilemma-Zone Extension", self.styles["SectionHeading"]))
        c3_3 = (
            "Change and clearance intervals use the ITE kinematic formulas in src/decision/clearance.py. Yellow = "
            f"t_r + v / (2a + 2gG) gives {clr['yellow_s']:.2f} s at 50 km/h; all-red = (W + L) / v gives "
            f"{clr['all_red_s']:.2f} s for a 20 m crossing. Protected left turns use {clr['left_yellow_s']:.1f} s yellow and "
            f"{clr['left_all_red_s']:.2f} s all-red. These values are used by the NEMA dual ring, the actuator, the "
            "fail-safe, preemption and the live policy.<br/>"
            "The actuated controller (src/decision/actuator.py) applies its rules in this order: minimum green, "
            "rest-in-green when no conflicting demand waits, max-out, dilemma-zone extension (a vehicle on the green "
            "approach above 30 km/h with a gap under 2.5 s), and gap-out. Max-out is checked before the dilemma-zone rule, "
            "so an extension can never hold green past maximum green; this ordering was a bug that has been fixed and "
            "covered by a test."
        )
        story.append(Paragraph(c3_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_4_nema_ts2_dual_ring(self, story: List[Any]) -> None:
        """Chapter 4: NEMA TS2 Dual-Ring 8-Phase Barrier Controller."""
        story.append(Paragraph("Chapter 4: NEMA TS2 Dual-Ring 8-Phase Barrier Architecture", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        story.append(Paragraph("4.1 The Dual-Ring Barrier State Machine", self.styles["SectionHeading"]))
        c4_1 = (
            "The NEMA TS2 convention, common in North American signal controllers, organises 8 vehicle phases into two "
            "concurrent rings separated by barriers. src/decision/nema_dual_ring.py implements this structure:"
        )
        story.append(Paragraph(c4_1, self.styles["BodyJustified"]))

        # NEMA Ring Diagram Table
        nema_diagram = [
            [Paragraph("<b>RING 1 (Top Ring)</b>", self.styles["TableHeader"]), Paragraph("Phase 1: SB Left", self.styles["TableHeader"]), Paragraph("Phase 2: NB Thru", self.styles["TableHeader"]), Paragraph("<b>BARRIER 1</b>", self.styles["TableHeader"]), Paragraph("Phase 3: WB Left", self.styles["TableHeader"]), Paragraph("Phase 4: EB Thru", self.styles["TableHeader"])],
            [Paragraph("<b>RING 2 (Bottom Ring)</b>", self.styles["TableHeader"]), Paragraph("Phase 5: NB Left", self.styles["TableHeader"]), Paragraph("Phase 6: SB Thru", self.styles["TableHeader"]), Paragraph("<b>BARRIER 2</b>", self.styles["TableHeader"]), Paragraph("Phase 7: EB Left", self.styles["TableHeader"]), Paragraph("Phase 8: WB Thru", self.styles["TableHeader"])],
            [Paragraph("<b>Barrier Stage</b>", self.styles["TableText"]), Paragraph("Stage 1 (Major Arterial N-S)", self.styles["TableText"]), Paragraph("Stage 1 (Major Arterial N-S)", self.styles["TableText"]), Paragraph("| Barrier |", self.styles["TableText"]), Paragraph("Stage 2 (Minor Cross-Street E-W)", self.styles["TableText"]), Paragraph("Stage 2 (Minor Cross-Street E-W)", self.styles["TableText"])],
        ]
        t_nema = Table(nema_diagram, colWidths=[104, 80, 80, 60, 80, 100])
        t_nema.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), self.c_secondary),
            ("BACKGROUND", (0, 1), (-1, 1), self.c_primary),
            ("BACKGROUND", (3, 0), (3, -1), colors.HexColor("#7c3aed")),
            ("BOX", (0, 0), (-1, -1), 1, self.c_border),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, self.c_border),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_nema)
        story.append(Spacer(1, 8))

        story.append(Paragraph("4.2 Concurrent Compatibility & Protected Left Turns", self.styles["SectionHeading"]))
        c4_2 = (
            "Phases may run together only if they are in opposite rings and on the same side of the barrier:<br/>"
            "• <b>Stage 1 (Major Arterial N-S):</b> {1,5}, {1,6}, {2,5}, {2,6}.<br/>"
            "• <b>Stage 2 (Minor Cross-Street E-W):</b> {3,7}, {3,8}, {4,7}, {4,8}.<br/>"
            "<b>Barrier synchronisation:</b> neither ring crosses into the next stage until both rings have finished "
            "their green and clearance intervals. A ring that reaches the barrier first waits in a RED_HOLD state for "
            "the other ring to gap out or max out."
        )
        story.append(Paragraph(c4_2, self.styles["BodyJustified"]))

        clr = vr.clearance()
        story.append(Paragraph("4.3 Gap-Out, Max-Out & Preemption", self.styles["SectionHeading"]))
        c4_3 = (
            "Each phase has its own timing configuration: (1) <b>minimum green</b> (7 s for through phases, 5 s for "
            "protected lefts) is never truncated; (2) <b>vehicle extension</b> of 2.5 s: if the headway exceeds it after "
            "minimum green, the phase gaps out; (3) <b>maximum green</b> (45-60 s for through phases, 20-25 s for lefts) "
            "forces a max-out under continuous demand; and (4) <b>emergency preemption</b>: on a confirmed emergency-vehicle "
            "request, the active phase runs its configured yellow (through phases "
            f"{clr['yellow_s']:.2f} s) and all-red ({clr['all_red_s']:.2f} s) before the target phase receives green. "
            "Preemption never shortens yellow below 3 s (MUTCD minimum). Note that the preemption logic is triggered by "
            "emergency class names (ambulance, fire, police); the fine-tuned detector's 7 classes do not include them, "
            "so in the current pipeline preemption is exercised through the studio controls and tests rather than by "
            "the detector."
        )
        story.append(Paragraph(c4_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_5_reinforcement_learning(self, story: List[Any]) -> None:
        """Chapter 5: Reinforcement Learning in SUMO."""
        story.append(Paragraph("Chapter 5: Reinforcement Learning in SUMO", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        story.append(Paragraph("5.1 SUMO Environment: State, Action, Reward", self.styles["SectionHeading"]))
        c5_1 = (
            "The learned controller is trained and evaluated in src/sumo/env.py, a Gymnasium environment around a SUMO "
            "single intersection driven through TraCI. The same environment hosts all controllers (Fixed-Time, "
            "Rule-Based actuated, and PPO), so they are compared on identical traffic."
        )
        story.append(Paragraph(c5_1, self.styles["BodyJustified"]))

        obs_table = [
            [self._p(h, "TableHeader") for h in ("Element", "Definition", "Notes")],
            [self._p("<b>Observation (basic)</b>"), self._p("Per-approach halting queue (4 approaches) + current phase + elapsed-green indicator"), self._p("Normalised to [0, 1]; a richer 12-value mode also exists")],
            [self._p("<b>Action</b>"), self._p("Discrete(2): 0 = keep phase, 1 = switch"), self._p("Minimum green (10 s) and yellow (3 s) are enforced by the environment, not the policy")],
            [self._p("<b>Decision step</b>"), self._p("5 s of simulated time"), self._p("SUMO advances 1 s per simulation step")],
            [self._p("<b>Training reward</b>"), self._p("Minus the vehicle-seconds of delay accrued during each decision step"), self._p("Halting vehicles plus vehicles waiting to enter, summed every second")],
            [self._p("<b>Algorithm</b>"), self._p("PPO (small MLP policy), parallel SUMO processes"), self._p("Domain-randomised seeds and demand patterns per episode")],
        ]
        story.append(self._data_table(obs_table, [100, 220, 184]))
        story.append(Spacer(1, 8))

        story.append(Paragraph("5.2 Safety Mask in the NEMA Studio Agent", self.styles["SectionHeading"]))
        c5_2 = (
            "The NEMA studio (src/rl/nema_agent.py) contains a separate dual-ring agent. It assembles a 16-value "
            "observation (8 phase queues, 4 directional PCU pressures, 2 elapsed-green ratios, barrier stage, barrier "
            "hold flag) and chooses among 5 actions (HOLD_BOTH, YIELD_RING1, YIELD_RING2, YIELD_BOTH, EXPEDITE_BARRIER). "
            "NEMASafetyActionMask marks an action illegal when the relevant ring has not reached minimum green or is in "
            "clearance. The agent's action choice is a queue-comparison rule rather than a trained network; if the "
            "chosen action is masked, the first legal action is substituted. Safety therefore rests on the controller "
            "state machine and the mask, not on anything the policy has learned."
        )
        story.append(Paragraph(c5_2, self.styles["BodyJustified"]))

        story.append(Paragraph("5.3 Training & Evaluation Protocol", self.styles["SectionHeading"]))
        n_seeds = next(iter(next(iter(vr.rl_paired().values())).values()))["n_seeds"]
        c5_3 = (
            "Training seeds are drawn from a range disjoint from the evaluation seeds, and the best checkpoint is chosen "
            "on separate validation seeds. Evaluation uses "
            f"{n_seeds} paired seeds (42-51) with Bernoulli arrivals under normal and stress demand. The delay metric is: "
            f"<b>{vr.rl_metric()}</b>.<br/>"
            "An earlier evaluator in this project was biased: it sampled throughput once per 5 s step and divided waiting "
            "time by the number of arrivals. With the corrected metric the original PPO agent had more delay than "
            "Fixed-Time, which led to retraining. Chapter 8 reports the current results exactly as the data gives them."
        )
        story.append(Paragraph(c5_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_6_streaming_architecture(self, story: List[Any]) -> None:
        """Chapter 6: Streaming & Fail-Safe Architecture."""
        story.append(Paragraph("Chapter 6: Streaming & Fail-Safe Architecture", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        story.append(Paragraph("6.1 Socket Buffer Lag", self.styles["SectionHeading"]))
        c6_1 = (
            "Network cameras stream continuously over RTSP. If frames are read synchronously with cv2.VideoCapture and "
            "the detection pipeline runs slower than the camera frame rate, unread frames accumulate in the buffer and the "
            "pipeline falls progressively behind real time. A signal controller acting on stale frames would serve queues "
            "that have already changed."
        )
        story.append(Paragraph(c6_1, self.styles["BodyJustified"]))

        story.append(Paragraph("6.2 Threaded Frame Reader & Single-Slot Buffer", self.styles["SectionHeading"]))
        c6_2 = (
            "src/inference/rtsp_stream.py decouples capture from inference with a ThreadedFrameReader:<br/>"
            "• <b>Background reader thread:</b> reads frames as fast as the source delivers them.<br/>"
            "• <b>Single-slot buffer (queue.Queue(maxsize=1)):</b> when a new frame arrives and the slot is full, the stale "
            "frame is discarded and replaced, so the consumer always receives the most recent frame.<br/>"
            "• <b>Effect:</b> lag no longer accumulates over time; the remaining latency is bounded by one frame interval "
            "plus inference time. End-to-end latency has not been benchmarked on a live camera."
        )
        story.append(Paragraph(c6_2, self.styles["BodyJustified"]))

        story.append(Paragraph("6.3 Reconnect & Fail-Safe Watchdog", self.styles["SectionHeading"]))
        c6_3 = (
            "If no frames arrive for 3 s the stream reader attempts to reconnect.<br/>"
            "Separately, src/decision/fail_safe.py implements a watchdog (NEMAFailSafeWatchdog) on the video heartbeat:<br/>"
            "1. <i>Short occlusions:</i> handled by the tracker, which keeps track identities across brief detection gaps.<br/>"
            "2. <i>Feed loss (heartbeat older than 2.0 s):</i> the watchdog enters FAILSAFE_ACTIVE and runs a pre-timed "
            "fallback plan with ITE clearance intervals until the feed recovers.<br/>"
            "Behaviour on a controller or host crash (for example, flashing operation) would be handled by the signal "
            "cabinet's own hardware and is outside this software."
        )
        story.append(Paragraph(c6_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_7_corridor_coordination(self, story: List[Any]) -> None:
        """Chapter 7: Arterial Corridor Green-Wave Coordination."""
        story.append(Paragraph("Chapter 7: Arterial Corridor Green-Wave Coordination", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        story.append(Paragraph("7.1 Robertson's Platoon Dispersion Model (1969)", self.styles["SectionHeading"]))
        c7_1 = (
            "Vehicles released by an upstream green travel as a platoon that spreads out as it moves downstream. "
            "src/decision/corridor_coordinator.py models this with Robertson's recurrence:"
        )
        story.append(Paragraph(c7_1, self.styles["BodyJustified"]))

        eq_robertson = "q_d(t) = F · q_u(t - T') + (1 - F) · q_d(t - 1),   F = 1 / (1 + alpha · beta · T),   T' = beta · T"
        story.append(Paragraph(f"<b>Robertson's Platoon Dispersion Equation:</b><br/>{eq_robertson}", self.styles["EquationBox"]))

        c7_1_desc = (
            "The code uses the commonly quoted defaults alpha = 0.35 and beta = 0.80, with T the link travel time. The "
            "model is used to predict the share of platoon arrivals that meet green and to compute progression "
            "bandwidth; it is not calibrated against field arrival profiles."
        )
        story.append(Paragraph(c7_1_desc, self.styles["BodyJustified"]))

        cor = vr.corridor()
        hl = vr.corridor_headline()
        off = hl["offsets_s"]
        story.append(Paragraph("7.2 Progression Offsets & Common Cycle", self.styles["SectionHeading"]))
        c7_2 = (
            f"All three junctions run a common cycle C = {hl['cycle_s']:.0f} s with {cor['arterial_green_s']:.0f} s of "
            "arterial green. The offset of junction j relative to Junction 1 is:"
        )
        story.append(Paragraph(c7_2, self.styles["BodyJustified"]))

        story.append(Paragraph("<b>Progression Offset Equation:</b><br/>theta_j = ( sum of d / v_prog ) mod C", self.styles["EquationBox"]))

        c7_2_desc = (
            "With a design speed of 45 km/h (12.5 m/s) and spacings of 400 m and 450 m, the offsets are "
            + ", ".join(f"{k} {v:.0f} s" for k, v in off.items()) + "."
        )
        story.append(Paragraph(c7_2_desc, self.styles["BodyJustified"]))

        story.append(Paragraph("7.3 Queue-Clearance Offset Adjustment", self.styles["SectionHeading"]))
        c7_3 = (
            "If a downstream junction holds a residual queue, a platoon arriving exactly at the theoretical offset would "
            "be stopped behind it. The coordinator can advance the downstream green by the time needed to discharge the "
            "queue: delta_theta = (Q / 5.0 m) × 1.9 s, capped at 18 s. This adjustment is part of the coordinator logic; "
            "the SUMO corridor experiment in Chapter 8 evaluates the fixed green-wave offsets above against simultaneous "
            "and random offsets."
        )
        story.append(Paragraph(c7_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_8_benchmarks_and_results(self, story: List[Any]) -> None:
        """Chapter 8: Experimental Results (all figures from verified_results)."""
        story.append(Paragraph("Chapter 8: Experimental Results", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        det = vr.detection()
        cnt = vr.counting()
        ph = vr.pcu_headline()
        hl = vr.corridor_headline()

        c8_intro = (
            "This chapter collects the measured results. Every figure below is read from reports/results_summary.json "
            "when the PDF is built. Signal-control comparisons use paired seeds (each controller sees the same random "
            "traffic) and report 95% confidence intervals of the paired difference."
        )
        story.append(Paragraph(c8_intro, self.styles["BodyJustified"]))
        story.append(Spacer(1, 4))

        story.append(Paragraph("8.1 Summary of Verified Results", self.styles["SectionHeading"]))

        rows = [
            ("Detection, 7 classes (test split)", f"mAP@0.5 {det['finetuned_map50_7cls']:.3f}; mAP@0.5:0.95 {det['finetuned_map50_95_7cls']:.3f}", "Fine-tuned YOLOv8n"),
            (f"Detection, {len(det['fair_classes'])} shared classes", f"mAP@0.5 {det['coco_map50_4cls']:.3f} -> {det['finetuned_map50_4cls']:.3f} ({det['delta_map50_4cls']:+.3f})", "COCO vs fine-tuned YOLOv8n"),
            ("Per-image vehicle count", f"MAE {cnt['mae']:.3f}; RMSE {cnt['rmse']:.3f}; R² {cnt['r2']:.3f}; Pearson r {cnt['pearson_r']:.3f}; exact match {cnt['exact_match_pct']:.1f}%", f"{cnt['images']} images, {cnt['gt_boxes']} boxes"),
            ("Literature PCU vs naive (SUMO, mixed)", f"{vr.pct(ph['literature_vs_naive_pct'])} delay", "Webster plan, paired seeds"),
            ("Calibrated PCU vs naive (SUMO, mixed)", f"{vr.pct(ph['calibrated_vs_naive_pct'], 2)} delay", "Webster plan, paired seeds"),
            (f"Corridor green wave, v/c {hl['design_v_over_c']:.2f}", f"Travel time {vr.pct(-hl['travel_time_reduction_pct'])}; stops {vr.pct(-hl['stops_reduction_pct'])}", f"vs simultaneous offsets, progressed direction, {hl['n_seeds']} seeds"),
            ("Corridor, opposite direction", f"Travel time {vr.pct(-hl['opposite_direction_travel_time_reduction_pct'])}", "vs simultaneous offsets"),
            (f"Corridor, oversaturated v/c {hl['oversaturated_v_over_c']:.2f}", f"Travel time {vr.pct(-hl['oversaturated_travel_time_reduction_pct'])}", "vs simultaneous offsets"),
        ]
        bench_table = [[self._p(h, "TableHeader") for h in ("Experiment", "Measured Result", "Comparison / Basis")]]
        for a, b, c in rows:
            bench_table.append([self._p(a), self._p(f"<b>{b}</b>"), self._p(c)])
        story.append(self._data_table(bench_table, [150, 200, 154]))
        story.append(Spacer(1, 6))

        corridor_note = (
            f"In the corridor, the green wave cut progressed-direction travel time with a 95% CI of the reduction of "
            f"[{hl['travel_time_ci95_abs'][0]:.1f}, {hl['travel_time_ci95_abs'][1]:.1f}] s and stops with a CI of "
            f"[{hl['stops_ci95_abs'][0]:.2f}, {hl['stops_ci95_abs'][1]:.2f}] stops/veh. The opposite direction also had "
            "shorter travel time than with simultaneous offsets, but more stops than with random offsets: one-way "
            "progression is a trade-off, not a free gain."
        )
        story.append(Paragraph(corridor_note, self.styles["BodyJustified"]))

        story.append(Paragraph("8.2 Reinforcement Learning vs Fixed-Time", self.styles["SectionHeading"]))
        rl_table = [[self._p(h, "TableHeader") for h in (
            "Demand", "Controller", "Fixed-Time Delay", "Controller Delay", "Delay Change", "95% CI of Reduction", "Verdict")]]
        for scenario, ctrls in vr.rl_paired().items():
            for name, r in ctrls.items():
                verdict = _ci_verdict(r["ci95_abs"], "Lower delay", "Higher delay", "No significant difference")
                rl_table.append([
                    self._p(scenario), self._p(name),
                    self._p(f"{r['baseline_mean']:.1f} s/veh"), self._p(f"{r['controller_mean']:.1f} s/veh"),
                    self._p(f"{vr.pct(-r['pct_reduction'])}"),
                    self._p(f"[{r['ci95_abs'][0]:.1f}, {r['ci95_abs'][1]:.1f}] s"),
                    self._p(f"<b>{verdict}</b>"),
                ])
        story.append(self._data_table(rl_table, [50, 64, 74, 74, 60, 92, 90]))
        story.append(Spacer(1, 6))
        story.append(Paragraph(_rl_overall_summary(), self.styles["BodyJustified"]))

        story.append(Paragraph("8.3 Limitations", self.styles["SectionHeading"]))
        c8_3 = (
            "• All signal-control results are from SUMO; none has been measured on a real intersection.<br/>"
            "• PCU calibration used simulated discharge headways; real factors must come from field headway data.<br/>"
            "• The video ground plane in Studio 01 is a default heuristic unless real landmarks are supplied, and its "
            "metric accuracy on real footage is unmeasured.<br/>"
            "• Fuel, emissions and emergency-response times were not measured in these experiments and are not claimed."
        )
        story.append(Paragraph(c8_3, self.styles["BodyJustified"]))
        story.append(PageBreak())

    def _build_chapter_9_examiner_defense_matrix(self, story: List[Any]) -> None:
        """Chapter 9: Viva Question Bank."""
        story.append(Paragraph("Chapter 9: Viva Question Bank", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        c9_intro = (
            "Answers to questions examiners are likely to ask, each tied to what the code and experiments show."
        )
        story.append(Paragraph(c9_intro, self.styles["BodyJustified"]))
        story.append(Spacer(1, 4))

        ph = vr.pcu_headline()
        cnt = vr.counting()
        det = vr.detection()
        clr = vr.clearance()

        qa_data = [
            ("Q1", "Why not use end-to-end RL directly from camera pixels?",
             "End-to-end RL from pixels is sample-inefficient and hard to inspect, and an unconstrained policy could request "
             "unsafe phase changes. OptiFlow separates perception, timing and safety: the learned policy only chooses keep or "
             "switch, while minimum green and yellow are enforced by the environment, and in the NEMA studio a safety mask "
             "and the dual-ring state machine block illegal transitions."),

            ("Q2", "Does PCU weighting actually help?",
             f"Not automatically. In SUMO, literature PCU factors gave {vr.pct(ph['literature_vs_naive_pct'])} delay against "
             f"naive counting on mixed traffic, while SUMO-calibrated factors gave {vr.pct(ph['calibrated_vs_naive_pct'], 2)}. "
             "The calibrated factors (for example bus "
             f"{ph['effective_pcu']['bus']:.2f} vs literature {ph['literature_pcu']['bus']:.1f}) are much closer to 1 "
             "because the simulated heavy vehicles discharge faster than the literature values assume. The lesson is that "
             "PCU factors must be calibrated locally."),

            ("Q3", "What happens if the camera feed drops?",
             "Short gaps are absorbed by the tracker. If the video heartbeat is older than 2.0 s, the fail-safe watchdog "
             "enters FAILSAFE_ACTIVE and runs a pre-timed fallback plan with ITE clearance intervals. The stream reader "
             "separately tries to reconnect after 3 s without frames."),

            ("Q4", "How accurate is the metric ground plane?",
             "The homography is computed with cv2.getPerspectiveTransform from 4 point pairs. With correct point pairs, a unit "
             "test shows the homography plus 4-state Kalman filter reading a 36 km/h vehicle as 36.0 km/h both near and far "
             "from the camera, where a flat pixel scale read 7.4 and 22.9 km/h. Studio 01 uses a default heuristic ground "
             "plane, and accuracy on real footage has not been measured."),

            ("Q5", "Doesn't Webster's formula fail near saturation?",
             "Yes: as Y approaches 1 the cycle length diverges. The three-regime optimiser uses Webster for Y &lt; 0.85, "
             "capacity equalisation for 0.85 &lt;= Y &lt; 0.95, and a fixed 120 s cycle with bottleneck gating for "
             "Y &gt;= 0.95."),

            ("Q6", "How does preemption avoid unsafe transitions?",
             "Preemption never switches directly to green. The active phase runs its configured yellow "
             f"({clr['yellow_s']:.2f} s for through phases) and all-red ({clr['all_red_s']:.2f} s), and yellow is never "
             "shortened below 3 s. Requests pass a temporal confirmation filter first."),

            ("Q7", "Why Eclipse SUMO?",
             "SUMO is open source, widely used for microscopic traffic research, controllable from Python through TraCI, "
             "and runs headless, which allows the scripted, seeded experiments reported here to be rerun by anyone."),

            ("Q8", "Why doesn't live video lag behind?",
             "The ThreadedFrameReader reads in a background thread into a single-slot queue (maxsize=1) and replaces the "
             "stale frame when a new one arrives, so inference always works on the most recent frame and lag does not "
             "accumulate. Absolute end-to-end latency has not been benchmarked."),

            ("Q9", "How good is the detector, and is the comparison fair?",
             f"The fine-tuned model scores mAP@0.5 {det['finetuned_map50_7cls']:.3f} over 7 classes, but the COCO model "
             f"lacks some of those classes, so the fair comparison is on {len(det['fair_classes'])} shared classes: "
             f"{det['coco_map50_4cls']:.3f} -> {det['finetuned_map50_4cls']:.3f}. Counting per image has MAE "
             f"{cnt['mae']:.3f} and R² {cnt['r2']:.3f}."),

            ("Q10", "Does the RL agent outperform fixed-time control?",
             "The answer is reported exactly as measured on paired seeds: " + " ".join(_rl_sentences())),
        ]

        for q_id, q_text, ans_text in qa_data:
            q_flow = [
                Paragraph(f"<b>{q_id}: \"{q_text}\"</b>", ParagraphStyle("QStyle", parent=self.styles["TableText"], textColor=self.c_primary, fontName="Helvetica-Bold", fontSize=8.5)),
                Spacer(1, 2),
                Paragraph(f"<b>Answer:</b> {ans_text}", self.styles["TableText"]),
                Spacer(1, 4),
            ]
            story.append(KeepTogether(q_flow))

        story.append(PageBreak())

    def _build_chapter_10_conclusion_and_codebase(self, story: List[Any]) -> None:
        """Chapter 10: Conclusion, Codebase & Future Work."""
        story.append(Paragraph("Chapter 10: Conclusion, Codebase & Future Work", self.styles["ChapterHeading"]))
        story.append(HRFlowable(width="100%", thickness=1, color=self.c_secondary, spaceBefore=2, spaceAfter=8))

        story.append(Paragraph("10.1 Codebase Structure", self.styles["SectionHeading"]))
        c10_1 = (
            "The repository is organised into decoupled layers with an automated pytest suite:"
        )
        story.append(Paragraph(c10_1, self.styles["BodyJustified"]))

        code_table = [
            [self._p(h, "TableHeader") for h in ("Repository Directory", "Module Components", "Responsibilities")],
            [self._p("src/models/"), self._p("detector.py"), self._p("YOLOv8 detection wrapper and ByteTrack tracking calls")],
            [self._p("src/analysis/"), self._p("kinematics.py, kalman.py, ipm.py, pcu.py, roi.py"), self._p("IPM homography, Kalman speed estimation, PCU conversion, lane ROIs")],
            [self._p("src/decision/"), self._p("webster.py, actuator.py, clearance.py, nema_dual_ring.py, fail_safe.py, corridor_coordinator.py"), self._p("Signal timing, actuated control, ITE clearance, NEMA state machine, watchdog, corridor offsets")],
            [self._p("src/rl/"), self._p("train.py, evaluate.py, controllers.py, nema_agent.py, live_policy.py"), self._p("PPO training and paired evaluation, baseline controllers, NEMA studio agent")],
            [self._p("src/inference/"), self._p("rtsp_stream.py, live_cctv_worker.py"), self._p("Threaded frame reader, single-slot buffer, live CCTV worker")],
            [self._p("src/sumo/"), self._p("env.py, network.py, corridor_network.py"), self._p("SUMO environment and network generation, TraCI control")],
            [self._p("src/reports/"), self._p("verified_results.py"), self._p("Single source of every result figure quoted in documents")],
            [self._p("app/studios/"), self._p("Streamlit studios 1 to 7"), self._p("Interactive demonstration interface")],
            [self._p("tests/"), self._p("pytest suite"), self._p("Unit and integration tests for the modules above")],
        ]
        story.append(self._data_table(code_table, [100, 170, 234]))
        story.append(Spacer(1, 8))

        ph = vr.pcu_headline()
        hl = vr.corridor_headline()
        story.append(Paragraph("10.2 Summary & Future Work", self.styles["SectionHeading"]))
        c10_2 = (
            "OptiFlow connects a vision pipeline to standard traffic-engineering methods and tests each claim in "
            "simulation. The clearest positive result is corridor coordination: green-wave offsets changed "
            f"progressed-direction travel time by {vr.pct(-hl['travel_time_reduction_pct'])} against simultaneous offsets. "
            "The most instructive result is the PCU experiment: literature factors changed delay by "
            f"{vr.pct(ph['literature_vs_naive_pct'])} against naive counting, and only calibrated factors avoided that "
            f"penalty. For reinforcement learning: {_rl_overall_summary()}<br/><br/>"
            "Future work: (1) measure saturation headways and PCU factors on real approaches; (2) calibrate the ground "
            "plane from surveyed landmarks and measure speed accuracy on real video; (3) add emergency-vehicle classes to "
            "the detector; (4) continue improving the learned controller under the corrected metric; and (5) "
            "hardware-in-the-loop testing against a physical signal controller."
        )
        story.append(Paragraph(c10_2, self.styles["BodyJustified"]))


def generate_master_thesis_pdf(output_path: Optional[Path] = None) -> Path:
    """Convenience functional interface to compile the thesis PDF."""
    generator = MasterThesisReportGenerator(output_path=output_path)
    return generator.generate()


if __name__ == "__main__":
    out_pdf = generate_master_thesis_pdf()
    print(f"Thesis PDF successfully created at: {out_pdf}")
