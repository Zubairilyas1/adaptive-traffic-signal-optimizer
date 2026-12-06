"""OptiFlow ITS - Final Comprehensive Academic Project Report PDF Generator.

Official Capstone / Final Project Submission Report.
Authors:
- Zubair (24i-3142)
- Tawassul (24i-3100)
- Samiullah (24i-3070)

Design & Formatting Specifications:
- Strictly Monochrome / Black & White palette (zero decorative colors)
- Times New Roman typography hierarchy (16pt Cover/Doc Title, 14pt H1, 13pt H2, 12pt Body with 15.6pt leading)
- ASCII Architecture Diagrams, Master Tables, Model Training Curves, Overfitting Analysis
- Complete Mathematical Formulations, Civil Safety Compliances (HCM/ITE/NEMA), and Edge Micro-Architecture
- Two-pass NumberedCanvas for 'Page X of Y' dynamic stamping and academic running headers
"""

from __future__ import annotations

import re

import os
from pathlib import Path
import sys
from typing import Any, List, Optional

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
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
from src.analysis.kinematics import FLOWING_KMH, HALT_HOLD_S, HALTED_KMH
from src.decision import clearance as clr
from src.reports import verified_results as vr
from src.reports.fonts import register_unicode_fonts  # noqa: E402

register_unicode_fonts()  # Greek symbols (α, θ, σ) need TrueType fonts


OUTPUT_DIR = config.ROOT / "reports"
OUTPUT_PDF_PATH = OUTPUT_DIR / "OptiFlow_Final_Project_Comprehensive_Report.pdf"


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
        # Suppress running header on formal cover page (Page 1)
        if self._pageNumber == 1:
            self.saveState()
            self.setFont("Times-Roman", 9)
            self.setFillColor(colors.HexColor("#333333"))
            self.drawString(54, 36, "OptiFlow ITS · Final Project Submission Report · Academic Year 2026")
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
        self.drawString(54, 752, "OPTIFLOW ITS: REAL-TIME ADAPTIVE TRAFFIC OPTIMIZATION & SURVEILLANCE")
        self.drawRightString(612 - 54, 752, "COMPREHENSIVE FINAL PROJECT REPORT")
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 746, 612 - 54, 746)

        # Running Bottom Footer
        self.setFont("Times-Roman", 8.5)
        self.drawString(54, 36, "DEPARTMENT OF COMPUTER SCIENCE & ARTIFICIAL INTELLIGENCE · CAPSTONE PROJECT")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(612 - 54, 36, page_str)
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 48, 612 - 54, 48)

        self.restoreState()


class FinalProjectReportGenerator:
    """Builder class for the comprehensive final project report PDF."""

    def __init__(self, filename: Path = OUTPUT_PDF_PATH) -> None:
        self.filename = filename
        self.doc = SimpleDocTemplate(
            str(self.filename),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54,
        )
        self.styles = getSampleStyleSheet()
        self._init_custom_styles()
        self.story: List[Any] = []

    def _init_custom_styles(self) -> None:
        """Create strict monochrome Times-Roman styles per academic requirements."""
        self.styles.add(
            ParagraphStyle(
                name="ReportDocTitle",
                fontName="Times-Bold",
                fontSize=18,
                leading=22,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#000000"),
                spaceAfter=8,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportDocSubtitle",
                fontName="Times-Italic",
                fontSize=12,
                leading=16,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#222222"),
                spaceAfter=14,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportMetaCenter",
                fontName="Times-Roman",
                fontSize=10,
                leading=14,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#333333"),
                spaceAfter=16,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportH1",
                fontName="Times-Bold",
                fontSize=14,
                leading=18,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
                spaceBefore=16,
                spaceAfter=6,
                keepWithNext=True,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportH2",
                fontName="Times-Bold",
                fontSize=13,
                leading=16.5,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#111111"),
                spaceBefore=12,
                spaceAfter=4,
                keepWithNext=True,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportH3",
                fontName="Times-Bold",
                fontSize=12,
                leading=15,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#222222"),
                spaceBefore=8,
                spaceAfter=3,
                keepWithNext=True,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportBody",
                fontName="Times-Roman",
                fontSize=12,
                leading=15.6,
                alignment=TA_JUSTIFY,
                textColor=colors.HexColor("#000000"),
                spaceAfter=7,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportBodyBold",
                fontName="Times-Bold",
                fontSize=12,
                leading=15.6,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
                spaceAfter=5,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportBullet",
                fontName="Times-Roman",
                fontSize=12,
                leading=15.6,
                alignment=TA_JUSTIFY,
                textColor=colors.HexColor("#000000"),
                leftIndent=18,
                firstLineIndent=-12,
                spaceAfter=5,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportFormulaBlock",
                fontName="Times-Roman",
                fontSize=11,
                leading=15,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#000000"),
                spaceBefore=4,
                spaceAfter=6,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportCodeSnippet",
                fontName="Courier",
                fontSize=8.5,
                leading=11,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
                spaceBefore=4,
                spaceAfter=6,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportTableCell",
                fontName="Times-Roman",
                fontSize=9.5,
                leading=12.5,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportTableCellBold",
                fontName="Times-Bold",
                fontSize=9.5,
                leading=12.5,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportTableCellHeader",
                fontName="Times-Bold",
                fontSize=9.5,
                leading=12.5,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#000000"),
            )
        )

    @staticmethod
    def _rl_sentences() -> List[str]:
        """One data-generated sentence per (scenario, controller) present in the results."""
        paired = vr.rl_paired()
        return [vr.rl_sentence(ctrl, sc) for sc in paired for ctrl in paired[sc]]

    @staticmethod
    def _rl_compact() -> str:
        """Short data-generated RL summary for the abstract, correct whichever way the sign goes."""
        paired = vr.rl_paired()
        parts = []
        for sc in paired:
            for ctrl, r in paired[sc].items():
                lo, hi = r["ci95_abs"]
                verdict = "significant" if (lo > 0 or hi < 0) else "not significant"
                parts.append(f"{ctrl} at {sc} demand {vr.pct(-r['pct_reduction'])} ({verdict})")
        return "; ".join(parts)

    def _record_chapter_page(self, flowable) -> None:
        """afterFlowable hook: remember the page each 'Chapter N:' heading lands on."""
        if isinstance(flowable, Paragraph) and flowable.style.name == "ReportH1":
            m = re.match(r"Chapter (\d+):", flowable.getPlainText())
            if m:
                self._toc_pages[int(m.group(1))] = self.doc.page

    def build_report(self) -> None:
        """Two passes: the first records real chapter pages, the second prints them in the TOC."""
        self._toc_pages: dict[int, int] = {}
        self.doc.afterFlowable = self._record_chapter_page
        for _ in range(2):
            self.story = []
            self._compose()
            self.doc.build(self.story, canvasmaker=NumberedCanvas)

    def _compose(self) -> None:
        """Assemble the complete comprehensive project report."""
        self._add_cover_page()
        self._add_table_of_contents()
        self._add_chapter_1_introduction()
        self._add_chapter_2_software_hardware_stack()
        self._add_chapter_3_system_architecture()
        self._add_chapter_4_dataset_engineering()
        self._add_chapter_5_model_training_and_overfitting()
        self._add_chapter_6_computer_vision_kinematics()
        self._add_chapter_7_civil_traffic_engineering()
        self._add_chapter_8_safety_governance_failsafe()
        self._add_chapter_9_reinforcement_learning_and_arterial()
        self._add_chapter_10_experimental_results_sumo()
        self._add_chapter_11_operations_hub_and_edge_deployment()
        self._add_chapter_12_discussion_limitations_conclusion()
        self._add_chapter_13_references_and_signoff()

    def _add_cover_page(self) -> None:
        """Formal Academic Front Cover Page."""
        self.story.append(Spacer(1, 15))
        self.story.append(
            Paragraph(
                "DEPARTMENT OF COMPUTER SCIENCE &amp; ARTIFICIAL INTELLIGENCE<br/>"
                "FINAL YEAR CAPSTONE PROJECT REPORT",
                self.styles["ReportDocSubtitle"],
            )
        )
        self.story.append(Spacer(1, 10))
        self.story.append(
            HRFlowable(width="100%", thickness=2.0, color=colors.HexColor("#000000"), spaceBefore=4, spaceAfter=14)
        )
        self.story.append(
            Paragraph(
                "OPTIFLOW ITS: INTELLIGENT COMPUTER VISION-BASED REAL-TIME ADAPTIVE TRAFFIC SIGNAL TIMING OPTIMIZATION &amp; MUNICIPAL SURVEILLANCE PLATFORM",
                self.styles["ReportDocTitle"],
            )
        )
        self.story.append(
            Paragraph(
                "An End-to-End Autonomous Municipal Infrastructure System Integrating Deep Neural Detection, "
                "Planar Inverse Perspective Metrology, Dual-Regime Actuation, NEMA TS 2 Safety Interlocks, "
                "and Microscopic Digital Twin Co-Simulation",
                self.styles["ReportDocSubtitle"],
            )
        )
        self.story.append(
            HRFlowable(width="100%", thickness=1.0, color=colors.HexColor("#444444"), spaceBefore=8, spaceAfter=20)
        )

        self.story.append(Spacer(1, 15))
        author_header = Paragraph("<b>PROJECT RESEARCH &amp; IMPLEMENTATION TEAM</b>", self.styles["ReportH3"])
        self.story.append(author_header)
        self.story.append(Spacer(1, 6))

        team_table_data = [
            [
                Paragraph("Student Name", self.styles["ReportTableCellHeader"]),
                Paragraph("University Roll Number", self.styles["ReportTableCellHeader"]),
                Paragraph("Project Responsibility &amp; Specialization", self.styles["ReportTableCellHeader"]),
            ],
            [
                Paragraph("<b>Zubair</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>24i-3142</b>", self.styles["ReportTableCell"]),
                Paragraph("Computer Vision Pipeline, Ground-Plane Metrology (IPM Homography), ByteTrack &amp; Kalman Kinematics", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Tawassul</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>24i-3100</b>", self.styles["ReportTableCell"]),
                Paragraph("Signal Actuation Algorithms, Webster Optimization, Dual-Regime Gating &amp; Safety", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Samiullah</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>24i-3070</b>", self.styles["ReportTableCell"]),
                Paragraph("Deep Reinforcement Learning (PPO), SUMO TraCI Digital Twin, Telemetry Systems", self.styles["ReportTableCell"]),
            ],
        ]

        t_team = Table(team_table_data, colWidths=[120, 110, 274])
        t_team.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        self.story.append(t_team)

        self.story.append(Spacer(1, 20))
        meta_block = (
            "<b>Academic Year:</b> 2026 &nbsp;|&nbsp; <b>Semester:</b> 5th Semester Final Examination<br/>"
            "<b>Evaluation Domain:</b> Artificial Intelligence, Computer Vision, &amp; Autonomous Transportation Systems<br/>"
            "<b>Software Build Target:</b> OptiFlow research prototype (evaluated offline and in SUMO simulation)<br/>"
            "<b>Document Classification:</b> Final Comprehensive Project Examination Report"
        )
        self.story.append(Paragraph(meta_block, self.styles["ReportMetaCenter"]))
        self.story.append(Spacer(1, 25))

        # Abstract Box
        abstract_title = Paragraph("<b>EXECUTIVE ABSTRACT</b>", self.styles["ReportH3"])
        det = vr.detection()
        cnt = vr.counting()
        cor = vr.corridor_headline()
        pcu_h = vr.pcu_headline()
        abstract_p = (
            "Urban traffic congestion causes large economic losses, fuel wastage, and emissions. "
            "Many signals still run static Time-of-Day (TOD) timing plans that cannot adapt to stochastic demand. "
            "Simple computer vision prototypes often count bounding boxes with hardcoded rules and ignore perspective distortion, "
            "fleet heterogeneity, and signal safety. "
            "This project presents <b>OptiFlow ITS</b>, a research prototype that detects, tracks and counts vehicles from video and "
            "turns those measurements into signal timing plans. OptiFlow integrates a fine-tuned 7-class YOLOv8n detector "
            f"(mAP@0.5 {det['finetuned_map50_7cls']:.3f} on a held-out {cnt['images']}-image test split), ByteTrack multi-object tracking, "
            "a 4-point inverse perspective mapping (IPM) homography with a 4-state constant-velocity Kalman filter for ground-plane speed, "
            "Passenger Car Unit (PCU) weighting, and Webster cycle optimisation with Webster's uniform-plus-overflow delay model. "
            "Signal changes use ITE yellow and all-red clearance intervals and a NEMA TS 2 dual-ring 8-phase barrier controller, and a "
            "camera-feed watchdog falls back to a pre-timed plan when perception fails. "
            f"In Eclipse SUMO with {cor['n_seeds']} paired seeds, green-wave offsets on a three-junction arterial reduced progressed-direction "
            f"travel time by {cor['travel_time_reduction_pct']:.1f}% and stops by {cor['stops_reduction_pct']:.1f}% versus simultaneous offsets. "
            f"A SUMO PCU experiment showed that literature PCU factors changed Webster-plan delay by {vr.pct(pcu_h['literature_vs_naive_pct'])} "
            "relative to naive counting, so PCU weighting helps only when the factors are calibrated. "
            "On a single SUMO intersection, the change in average delay relative to Fixed-Time control was: "
            + self._rl_compact()
            + " (Chapter 10)."
        )
        self.story.append(KeepTogether([abstract_title, Paragraph(abstract_p, self.styles["ReportBody"])]))
        self.story.append(PageBreak())

    def _add_table_of_contents(self) -> None:
        """Formal Table of Contents & Structure Overview."""
        self.story.append(Paragraph("TABLE OF CONTENTS", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=10)
        )

        toc_items = [
            ("Chapter 1: Introduction, Problem Statement &amp; Contributions", str(self._toc_pages.get(1, ""))),
            ("Chapter 2: Project Software &amp; Hardware Technology Stack", str(self._toc_pages.get(2, ""))),
            ("Chapter 3: End-to-End System Architecture &amp; Studio Modules", str(self._toc_pages.get(3, ""))),
            ("Chapter 4: Dataset Acquisition, Cleansing &amp; Class Engineering", str(self._toc_pages.get(4, ""))),
            ("Chapter 5: Neural Object Detector Fine-Tuning &amp; Overfitting Analysis", str(self._toc_pages.get(5, ""))),
            ("Chapter 6: Computer Vision Kinematics, IPM Metrology &amp; Headway Tracking", str(self._toc_pages.get(6, ""))),
            ("Chapter 7: Civil Traffic Engineering, PCU Dynamics &amp; Webster Optimization", str(self._toc_pages.get(7, ""))),
            ("Chapter 8: Safety Governance, NEMA Dual-Ring Interlocks &amp; Fail-Safe Fallback", str(self._toc_pages.get(8, ""))),
            ("Chapter 9: Deep Reinforcement Learning (PPO) &amp; Arterial Corridor Coordination", str(self._toc_pages.get(9, ""))),
            ("Chapter 10: Experimental Results, Digital Twin Co-Simulation &amp; SUMO Validation", str(self._toc_pages.get(10, ""))),
            ("Chapter 11: Operations Dashboard, Processing Pipeline &amp; Edge Hardware Constraints", str(self._toc_pages.get(11, ""))),
            ("Chapter 12: Discussion, Technical Limitations &amp; Future Research Roadmaps", str(self._toc_pages.get(12, ""))),
            ("Chapter 13: Submission Sign-off &amp; References", str(self._toc_pages.get(13, ""))),
        ]

        toc_table_data = [
            [
                Paragraph("<b>Report Chapter &amp; Technical Sub-Section</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Page</b>", self.styles["ReportTableCellHeader"]),
            ]
        ]
        for title, pg in toc_items:
            toc_table_data.append([
                Paragraph(title, self.styles["ReportTableCell"]),
                Paragraph(f"<b>{pg}</b>", self.styles["ReportTableCellHeader"]),
            ])

        t_toc = Table(toc_table_data, colWidths=[444, 60])
        t_toc.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#888888")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        self.story.append(t_toc)
        self.story.append(Spacer(1, 14))

    def _add_chapter_1_introduction(self) -> None:
        """Chapter 1: Introduction and Problem Statement."""
        self.story.append(Paragraph("Chapter 1: Introduction, Problem Statement &amp; Project Objectives", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "Traffic congestion in metropolitan centers represents one of the most critical civil challenges of modern urban planning. "
            "Millions of driver-hours are lost annually, atmospheric carbon emissions surge during idling, and commercial logistics experience "
            "unpredictable transit delays. The fundamental root cause of urban gridlock lies in obsolete traffic control infrastructure. "
            "The overwhelming majority of signalized intersections operate on fixed-time Time-of-Day (TOD) clocks programmed decades ago "
            "using static historical counts. These rigid timers cannot react to sudden demand surges, asymmetric lane blockages, adverse weather "
            "delays, or special events, routinely providing green indications to completely vacant lanes while heavily congested approaches "
            "are held in red."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        p2 = (
            "While intelligent traffic control using computer vision has been explored in academic literature, the vast majority of existing "
            "solutions represent fragile, superficial prototypes (frequently dismissed as 'toy projects'). These prototypes typically call an "
            "un-calibrated object detector on a single camera stream, count bounding boxes inside an arbitrary image polygon, and toggle a light "
            "using naive conditional heuristics. When deployed onto physical roads, such naive scripts experience catastrophic failure: "
            "(1) Perspective distortion misidentifies foreground cars as huge queues while missing background buses; (2) Moving vehicles passing "
            "through green lights are counted as 'queued' traffic, causing endless green extensions; (3) Mixed fleets (motorcycles, auto-rickshaws, "
            "heavy trucks) are treated as identical units, violating road capacity laws; (4) Lights switch abruptly without yellow clearance, "
            "trapping drivers in fatal dilemma zones; and (5) Software crashes freeze signals, causing head-on collisions."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        self.story.append(Paragraph("1.1 Project Objectives &amp; Technical Scope", self.styles["ReportH2"]))
        p3 = (
            "The primary objective of the <b>OptiFlow ITS</b> project is to design, implement, and evaluate a complete "
            "Intelligent Transportation System prototype for vision-driven signal timing optimization. "
            "Specific engineering objectives include:"
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

        objs = [
            "<b>1. Deep Neural Perception with Regional Adaptation:</b> Fine-tune a lightweight YOLOv8n detector to achieve &gt;90% mAP on "
            "heterogeneous traffic classes, specifically detecting regional vehicles (autorickshaws, motorcycles, buses, tractors) missed by standard COCO models.",
            "<b>2. Projective Metric Metrology:</b> Implement 4-point Inverse Perspective Mapping (IPM) with an OpenCV homography "
            "(<code>cv2.getPerspectiveTransform</code>) to map camera pixels onto ground-plane coordinates in metres, reducing perspective distortion.",
            "<b>3. Kinematic State Tracking &amp; Queue Isolation:</b> Track vehicles with ByteTrack and estimate ground-plane speed with a 4-state "
            f"constant-velocity Kalman filter, so that standing queues (below {HALTED_KMH:.0f} km/h) are separated from moving traffic.",
            "<b>4. Traffic Engineering Formulation:</b> Weight demand with Passenger Car Unit (PCU) factors, estimate saturation flow (<i>S</i>) from "
            "discharge headways, and compute cycle lengths and green splits with Webster's method and Webster's delay model.",
            "<b>5. Safety Governance &amp; Fail-Safe Architecture:</b> Apply ITE yellow and all-red clearance intervals, NEMA TS 2 dual-ring 8-phase "
            "barrier logic, and a camera-feed watchdog that falls back to a pre-timed plan.",
            "<b>6. Arterial Coordination &amp; Reinforcement Learning:</b> Compute green-wave offsets and Robertson platoon dispersion for a multi-junction "
            "arterial, and train a Proximal Policy Optimization (PPO) agent that is evaluated against Fixed-Time control in Eclipse SUMO.",
        ]
        for obj in objs:
            self.story.append(Paragraph(obj, self.styles["ReportBullet"]))

        self.story.append(Paragraph("1.2 Selected Path, Methodology &amp; Machine-Learning Justification", self.styles["ReportH2"]))
        self.story.append(Paragraph(
            "<b>Selected path: Path A (software-based).</b> The core functionality depends on a neural network (a fine-tuned YOLOv8n "
            "object detector) and the complete system is deployed as an interactive Streamlit application.", self.styles["ReportBody"]))
        self.story.append(Paragraph(
            "<b>Why this ML algorithm for this use case.</b> A traffic signal must know how much demand waits on each approach. "
            "The input is a road-camera video frame (RGB, letterboxed to 640x640 px); the detector outputs one bounding box, class "
            "(car, motorcycle, autorickshaw, van, tractor, bus, truck) and confidence per vehicle. A one-stage detector is required "
            "because the system must <i>locate</i> and <i>classify</i> many vehicles per frame in real time on a CPU: YOLOv8n "
            "(about 3 million parameters) runs at video rate on a laptop, and its boxes feed a tracker, lane counting and "
            "Passenger-Car-Unit weighting. Classification alone (one label per image) or a two-stage detector (too slow on a CPU) "
            "would not support this decision. The class matters for the real-world decision: a bus or truck uses about 3.5 times the "
            "road capacity of a car, so the signal plan depends on the class mix, not only the vehicle count.", self.styles["ReportBody"]))
        self.story.append(Paragraph("<b>Methodology.</b> The project followed these steps:", self.styles["ReportBody"]))
        for step in [
            "<b>1. Problem definition:</b> users (traffic authorities, signal engineers), inputs (camera video), outputs (counts, "
            "queues, signal timing plan) and impact (lower delay) were fixed first.",
            "<b>2. Data:</b> three public annotated traffic datasets were merged into one 7-class YOLO dataset (Chapter 4).",
            "<b>3. Model:</b> YOLOv8n pre-trained on COCO was fine-tuned on the merged training split and evaluated on the untouched "
            "test split with precision, recall and mAP (Chapters 5 and 10).",
            "<b>4. Perception pipeline:</b> ByteTrack tracking, lane polygons with hysteresis, PCU weighting, a 4-point homography "
            "for metres and a Kalman filter for speeds and queues (Chapter 6).",
            "<b>5. Decision layer:</b> Webster signal timing, an actuated controller, ITE clearance and a fail-safe watchdog "
            "(Chapters 7 and 8); a PPO agent and a green-wave corridor were evaluated in SUMO (Chapter 9).",
            "<b>6. Evaluation:</b> detection metrics on the test split, count accuracy, and paired-seed SUMO experiments with "
            "95% confidence intervals (Chapter 10).",
            "<b>7. Deployment and testing:</b> the Streamlit application (upload or stream video, run the model, view counts, "
            "queues and the signal plan), automated tests, and an end-to-end test with real YouTube traffic video documented in "
            "the user manual (<code>docs/manual/OptiFlow_User_Manual.pdf</code>).",
        ]:
            self.story.append(Paragraph(step, self.styles["ReportBullet"]))

    def _add_chapter_2_software_hardware_stack(self) -> None:
        """Chapter 2: Complete Software and Hardware Stack."""
        self.story.append(Paragraph("Chapter 2: Project Software &amp; Hardware Technology Stack", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "OptiFlow ITS is built entirely on an open-source, reproducible technology stack. Table 2.1 documents the exact software products, libraries, compilers, and hardware targets utilized."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        stack_table_data = [
            [
                Paragraph("Technology Layer", self.styles["ReportTableCellHeader"]),
                Paragraph("Product / Library / Tool", self.styles["ReportTableCellHeader"]),
                Paragraph("Version / Target", self.styles["ReportTableCellHeader"]),
                Paragraph("Specific Engineering Function in OptiFlow", self.styles["ReportTableCellHeader"]),
            ],
            [
                Paragraph("<b>Core Language</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Python Runtime", self.styles["ReportTableCell"]),
                Paragraph("v3.12.10 (64-bit)", self.styles["ReportTableCell"]),
                Paragraph("Base execution runtime with strict static typing annotations.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Deep Learning Framework</b>", self.styles["ReportTableCellBold"]),
                Paragraph("PyTorch &amp; TorchVision", self.styles["ReportTableCell"]),
                Paragraph("v2.2+ (CUDA 12.1)", self.styles["ReportTableCell"]),
                Paragraph("Tensor execution, GPU backpropagation, and neural weight compilation.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Object Detection Engine</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Ultralytics YOLOv8", self.styles["ReportTableCell"]),
                Paragraph("YOLOv8n (Nano)", self.styles["ReportTableCell"]),
                Paragraph("Real-time 7-class feature extraction, anchor-free decoupled box regression.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Computer Vision &amp; IPM</b>", self.styles["ReportTableCellBold"]),
                Paragraph("OpenCV (cv2)", self.styles["ReportTableCell"]),
                Paragraph("v4.9.0", self.styles["ReportTableCell"]),
                Paragraph("Video decoding, 4-point homography (getPerspectiveTransform), visualization.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Multi-Object Tracking</b>", self.styles["ReportTableCellBold"]),
                Paragraph("ByteTrack (Ultralytics) + Kalman Filter", self.styles["ReportTableCell"]),
                Paragraph("bytetrack.yaml + 4-state CV Kalman", self.styles["ReportTableCell"]),
                Paragraph("Track identity across frames; ground-plane speed from a 4-state Kalman filter.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Microscopic Simulation</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Eclipse SUMO &amp; TraCI", self.styles["ReportTableCell"]),
                Paragraph("SUMO v1.20+", self.styles["ReportTableCell"]),
                Paragraph("Digital twin simulation, Krauss car-following physics, synthetic testing.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Reinforcement Learning</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Stable-Baselines3 PPO", self.styles["ReportTableCell"]),
                Paragraph("MlpPolicy", self.styles["ReportTableCell"]),
                Paragraph("Actor-critic policy gradient with clipped surrogate loss (<i>L</i><sup>CLIP</sup>).", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Operations Dashboard</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Streamlit &amp; Altair", self.styles["ReportTableCell"]),
                Paragraph("Streamlit v1.64.0", self.styles["ReportTableCell"]),
                Paragraph("Municipal operations hub, multi-camera telemetry, dual-theme UI.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Data Storage &amp; Logging</b>", self.styles["ReportTableCellBold"]),
                Paragraph("SQLite3 (WAL Mode)", self.styles["ReportTableCell"]),
                Paragraph("SQLite 3.45+", self.styles["ReportTableCell"]),
                Paragraph("Local telemetry persistence and audit trails (<code>src/db/database.py</code>).", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Document Engine</b>", self.styles["ReportTableCellBold"]),
                Paragraph("ReportLab Publishing Toolkit", self.styles["ReportTableCell"]),
                Paragraph("ReportLab v5.1.0", self.styles["ReportTableCell"]),
                Paragraph("Automated formal academic report and defense whitepaper generation.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Target Hardware</b>", self.styles["ReportTableCellBold"]),
                Paragraph("x86-64 workstation (dev) / NVIDIA edge (future)", self.styles["ReportTableCell"]),
                Paragraph("RTX GPU; Jetson Orin not tested", self.styles["ReportTableCell"]),
                Paragraph("Development and evaluation hardware; edge latency has not been benchmarked.", self.styles["ReportTableCell"]),
            ],
        ]

        t_stack = Table(stack_table_data, colWidths=[95, 120, 105, 184])
        t_stack.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.story.append(t_stack)
        self.story.append(Spacer(1, 10))

    def _build_architecture_figure(self) -> Drawing:
        """Build a crisp monochrome IEEE-grade vector flowchart for Figure 3.1."""
        width = 500
        box_h = 46
        gap = 16
        stages = [
            (
                "STAGE A",
                "PERCEPTION & METROLOGY",
                "Video / IP Camera -> YOLOv8n (640x640, 7 classes) -> 4-Point IPM Homography -> Ground Plane (m)",
                "Modules: src/models/detector.py, src/analysis/ipm.py, ipm_calibration.py",
            ),
            (
                "STAGE B",
                "TRACKING & KINEMATICS",
                "ByteTrack MOT -> 4-State CV Kalman [X, Y, Vx, Vy] -> HALTED (<5) / CREEPING / FLOWING (>=15 km/h)",
                "Stop-line passage timestamps -> Discharge headway (h) -> Dynamic saturation flow (S)  [kalman.py, kinematics.py]",
            ),
            (
                "STAGE C",
                "CAPACITY-AWARE DEMAND",
                "Modal PCU Weighting (0.5 - 3.5 PCU) -> Phase flow ratios y_i = q_i / S_i -> Critical ratio Y = sum(y_i)",
                "Modules: src/analysis/pcu.py, src/analysis/saturation.py, src/analysis/counting.py",
            ),
            (
                "STAGE D",
                "SIGNAL TIMING & ACTUATION",
                "Webster C0 + 3-Regime Optimiser (Y < 0.85 | 0.85 - 0.95 | >= 0.95) -> Actuated Gap-Out Controller",
                "Rule order: min-green -> rest-in-green -> max-out -> dilemma-zone extension -> gap-out  [dual_regime.py]",
            ),
            (
                "STAGE E",
                "SAFETY GOVERNANCE & FAIL-SAFE",
                "ITE Kinematic Yellow & All-Red Clearance -> NEMA TS 2 Dual-Ring 8-Phase Barrier Interlock",
                "Camera-feed watchdog (2.0 s timeout / occlusion check) -> Safe pre-timed fallback  [nema_dual_ring.py, fail_safe.py]",
            ),
            (
                "STAGE F",
                "DIGITAL TWIN & CORRIDOR EVALUATION",
                "Single-Junction SUMO (10 paired seeds): Fixed-Time vs Rule-Based vs PPO / PPO v2",
                "3-Junction Arterial: Green-wave offsets, Robertson platoon dispersion, progression bandwidth  [corridor_coordinator.py]",
            ),
        ]

        header_h = 22
        total_h = header_h + 10 + len(stages) * box_h + (len(stages) - 1) * gap + 8
        d = Drawing(width, total_h)

        # Outer framing border
        d.add(
            Rect(
                0,
                0,
                width,
                total_h,
                fillColor=colors.white,
                strokeColor=colors.HexColor("#222222"),
                strokeWidth=0.9,
                rx=3,
                ry=3,
            )
        )
        # Top monochrome title banner
        d.add(
            Rect(
                0,
                total_h - header_h,
                width,
                header_h,
                fillColor=colors.HexColor("#1A1A1A"),
                strokeColor=colors.HexColor("#1A1A1A"),
                strokeWidth=0.5,
            )
        )
        d.add(
            String(
                width / 2,
                total_h - header_h + 7,
                "OPTIFLOW ITS — END-TO-END 6-STAGE PROCESSING PIPELINE",
                fontName="Times-Bold",
                fontSize=9.5,
                fillColor=colors.white,
                textAnchor="middle",
            )
        )

        pad_x = 12
        box_w = width - 2 * pad_x
        badge_w = 56
        y_top = total_h - header_h - 10

        for idx, (tag, title, line1, line2) in enumerate(stages):
            y = y_top - (idx + 1) * box_h - idx * gap

            # Stage card box
            d.add(
                Rect(
                    pad_x,
                    y,
                    box_w,
                    box_h,
                    fillColor=colors.HexColor("#F8F8F8"),
                    strokeColor=colors.HexColor("#333333"),
                    strokeWidth=0.75,
                    rx=2,
                    ry=2,
                )
            )
            # Left dark stage badge
            d.add(
                Rect(
                    pad_x,
                    y,
                    badge_w,
                    box_h,
                    fillColor=colors.HexColor("#262626"),
                    strokeColor=colors.HexColor("#262626"),
                    strokeWidth=0.5,
                    rx=2,
                    ry=2,
                )
            )
            d.add(
                String(
                    pad_x + badge_w / 2,
                    y + box_h / 2 - 3,
                    tag,
                    fontName="Times-Bold",
                    fontSize=8.5,
                    fillColor=colors.white,
                    textAnchor="middle",
                )
            )

            # Stage title + two clean content lines
            tx = pad_x + badge_w + 8
            d.add(
                String(
                    tx,
                    y + box_h - 13,
                    title,
                    fontName="Times-Bold",
                    fontSize=8.8,
                    fillColor=colors.black,
                )
            )
            d.add(
                String(
                    tx,
                    y + box_h - 26,
                    line1,
                    fontName="Times-Roman",
                    fontSize=8.2,
                    fillColor=colors.HexColor("#111111"),
                )
            )
            d.add(
                String(
                    tx,
                    y + 7,
                    line2,
                    fontName="Times-Italic",
                    fontSize=7.7,
                    fillColor=colors.HexColor("#444444"),
                )
            )

            # Downward connector arrow to next stage
            if idx < len(stages) - 1:
                cx = width / 2
                y_start = y
                y_end = y - gap + 3
                d.add(Line(cx, y_start, cx, y_end, strokeColor=colors.black, strokeWidth=1.0))
                d.add(
                    Polygon(
                        [cx - 3.8, y_end + 3.5, cx + 3.8, y_end + 3.5, cx, y_end - 2.5],
                        fillColor=colors.black,
                        strokeColor=colors.black,
                    )
                )

        return d

    def _add_chapter_3_system_architecture(self) -> None:
        """Chapter 3: End-to-End System Architecture and Studios."""
        self.story.append(Paragraph("Chapter 3: End-to-End System Architecture &amp; Studio Modules", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "OptiFlow ITS is organized as a modular pipeline (perception, kinematics, demand, timing, safety) exposed through "
            "seven Streamlit studio pages. Data flows from video ingestion through detection, tracking and ground-plane metrology "
            "to signal timing decisions, which are exercised in software and in SUMO simulation. "
            "Figure 3.1 illustrates the complete six-stage end-to-end processing architecture."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))
        self.story.append(Spacer(1, 4))

        caption_style = ParagraphStyle(
            name="FigureCaption31",
            parent=self.styles["ReportBody"],
            fontName="Times-Italic",
            fontSize=9.5,
            leading=12,
            alignment=TA_CENTER,
            spaceBefore=5,
            spaceAfter=10,
            textColor=colors.HexColor("#222222"),
        )
        self.story.append(
            KeepTogether(
                [
                    self._build_architecture_figure(),
                    Paragraph(
                        "<b>Figure 3.1:</b> OptiFlow ITS end-to-end six-stage cyber-physical architecture, "
                        "from video perception and IPM metrology through Webster/NEMA actuation to SUMO evaluation.",
                        caption_style,
                    ),
                ]
            )
        )

        studios_summary = [
            ("Studio 01 (Intersection Analysis):", "Runs YOLOv8n detection and ByteTrack tracking on a video or camera feed, maps positions to the ground plane with a "
             "IPM homography (a surveyed 4-point calibration from the studio's calibration panel, or a heuristic default scaled to the frame), decomposes queues by speed, and logs telemetry to SQLite."),
            ("Studio 02 (Signal Plan):", "Compares a baseline plan with the adaptive Webster plan and reports Webster delay per approach."),
            ("Studio 03 (Model &amp; Metrics):", "Shows detector accuracy, counting accuracy and training curves for the fine-tuned model."),
            ("Studio 04 (RL Signal Control):", "Runs SUMO via TraCI and compares the PPO policy with Rule-Based (actuated) and Fixed-Time control."),
            ("Studio 05 (NEMA 8-Phase):", "Visualises the NEMA TS 2 dual-ring 8-phase barrier controller and its clearance intervals."),
            ("Studio 06 (Live CCTV):", "Ingests an IP / RTSP camera stream and drives the actuated controller from live detections."),
            ("Studio 07 (Corridor Coordination):", "Computes green-wave offsets, Robertson platoon dispersion and progression bandwidth for a multi-junction arterial."),
        ]
        for name, desc in studios_summary:
            self.story.append(Paragraph(f"<b>{name}</b> {desc}", self.styles["ReportBullet"]))

    def _add_chapter_4_dataset_engineering(self) -> None:
        """Chapter 4: Dataset Engineering, Cleansing and Classes."""
        self.story.append(Paragraph("Chapter 4: Dataset Acquisition, Cleansing &amp; Class Engineering", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "A foundational limitation of off-the-shelf object detectors (such as standard COCO pre-trained models) is their failure "
            "to represent developing and regional traffic ecosystems. COCO contains general categories ('car', 'motorcycle', 'bus', 'truck'), "
            "but completely lacks critical classes that dominate urban South Asian and global mixed traffic: <b>autorickshaws (three-wheelers)</b>, "
            "<b>light commercial vans</b>, and <b>agricultural tractors</b>. Furthermore, standard models misclassify autorickshaws as motorcycles "
            "or cars, invalidating traffic engineering capacity calculations."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        self.story.append(Paragraph("4.1 Dataset Origin, Hierarchy &amp; Ingestion Pipeline", self.styles["ReportH2"]))
        p2 = (
            "The training dataset was assembled from three public Roboflow Universe traffic datasets: a base set (bus, car, motorbike, truck), "
            "an Indian traffic-objects set, and a set that adds vans and three-wheelers. "
            "Raw annotations are stored under <code>data/raw/</code> (one folder per source). Because external datasets "
            "exhibit divergent naming conventions (e.g., 'three-wheeler', 'rickshaw', 'vikram', 'auto-rickshaw'), we engineered an automated "
            "dataset reconciliation and merge pipeline in <code>scripts/merge_datasets.py</code>."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        self.story.append(Paragraph("4.2 Target Class Taxonomy &amp; Annotation Normalization", self.styles["ReportH2"]))
        p3 = (
            "The pipeline maps all raw annotations into a strict, canonical seven-class taxonomy optimized for traffic capacity modeling. "
            "Table 4.1 defines the seven target classes, their re-indexed class IDs, canonical aliases, and the PCU factor used for each. "
            "The PCU factors are literature values taken from <code>src/config.py</code>; they are marked there as not verified against "
            "the IRC:106-1990 document text, and Chapter 7 tests them in SUMO."
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

        class_table_data = [
            [
                Paragraph("Class ID", self.styles["ReportTableCellHeader"]),
                Paragraph("Canonical Class Name", self.styles["ReportTableCellHeader"]),
                Paragraph("Normalized Raw Aliases in Datasets", self.styles["ReportTableCellHeader"]),
                Paragraph("Literature PCU Factor", self.styles["ReportTableCellHeader"]),
                Paragraph("Traffic Engineering Justification", self.styles["ReportTableCellHeader"]),
            ],
            [
                Paragraph("<b>0</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Car</b>", self.styles["ReportTableCell"]),
                Paragraph("cars, sedan, suv, automobile, taxi", self.styles["ReportTableCell"]),
                Paragraph(f"{config.PCU_FACTORS['car']:.2f} PCU", self.styles["ReportTableCell"]),
                Paragraph("Standard passenger car baseline unit for capacity calibration.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>1</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Motorcycle</b>", self.styles["ReportTableCell"]),
                Paragraph("motorbike, two-wheeler, scooter, moped", self.styles["ReportTableCell"]),
                Paragraph(f"{config.PCU_FACTORS['motorcycle']:.2f} PCU", self.styles["ReportTableCell"]),
                Paragraph("High maneuverability; lane-filtering discharge dynamics.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>2</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Autorickshaw</b>", self.styles["ReportTableCell"]),
                Paragraph("auto, rickshaw, auto-rickshaw, three-wheeler, vikram", self.styles["ReportTableCell"]),
                Paragraph(f"{config.PCU_FACTORS['autorickshaw']:.2f} PCU", self.styles["ReportTableCell"]),
                Paragraph("Three-wheeled motorized paratransit; distinct acceleration footprint.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>3</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Van</b>", self.styles["ReportTableCell"]),
                Paragraph("pickup-van, pickup van, microbus, minibus", self.styles["ReportTableCell"]),
                Paragraph(f"{config.PCU_FACTORS['van']:.2f} PCU", self.styles["ReportTableCell"]),
                Paragraph("Light commercial freight and shared passenger vans.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>4</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Tractor</b>", self.styles["ReportTableCell"]),
                Paragraph("tractor, agricultural tractor", self.styles["ReportTableCell"]),
                Paragraph(f"{config.PCU_FACTORS['tractor']:.2f} PCU", self.styles["ReportTableCell"]),
                Paragraph("Slow-moving heavy agricultural vehicles on peri-urban links.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>5</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Bus</b>", self.styles["ReportTableCell"]),
                Paragraph("bus, public transit bus, coach", self.styles["ReportTableCell"]),
                Paragraph(f"{config.PCU_FACTORS['bus']:.2f} PCU", self.styles["ReportTableCell"]),
                Paragraph("Mass transit vehicles; large spatial footprint, long start-up lost time.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>6</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<b>Truck</b>", self.styles["ReportTableCell"]),
                Paragraph("truck, lorry, heavy truck, commercial truck", self.styles["ReportTableCell"]),
                Paragraph(f"{config.PCU_FACTORS['truck']:.2f} PCU", self.styles["ReportTableCell"]),
                Paragraph("Multi-axle logistics freight; high inertia, extended stopping distances.", self.styles["ReportTableCell"]),
            ],
        ]

        t_class = Table(class_table_data, colWidths=[45, 80, 140, 75, 164])
        t_class.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.story.append(t_class)
        self.story.append(Spacer(1, 10))

        self.story.append(Paragraph("4.3 Dataset Partitioning &amp; Data Augmentation Rigor", self.styles["ReportH2"]))
        cnt = vr.counting()
        p4 = (
            "The cleaned, canonical dataset was compiled into <code>data/processed/traffic/</code>. The merge script keeps each source "
            "dataset's own train / valid / test partition, so no test image is used for training. The independent test split contains "
            f"<b>{cnt['images']:,} images</b> with <b>{cnt['gt_boxes']:,} ground-truth vehicle boxes</b>. During training we used the "
            "Ultralytics default online augmentations (mosaic, HSV colour jitter, random translation and scaling, and horizontal flips) "
            "to improve generalization across illumination and viewpoint."
        )
        self.story.append(Paragraph(p4, self.styles["ReportBody"]))

        self.story.append(Paragraph("4.4 Preprocessing, Model Inputs/Outputs &amp; Data Limitations", self.styles["ReportH2"]))
        self.story.append(Paragraph("<b>Preprocessing</b> (<code>scripts/merge_datasets.py</code>, then Ultralytics at training time):",
                                    self.styles["ReportBody"]))
        for step in [
            "Class names from every source are normalised (lower case, aliases such as 'three-wheeler', 'rickshaw' and 'vikram' "
            "mapped to <i>autorickshaw</i>) and re-indexed to the 7 target classes.",
            "Non-target classes (for example obstacles and 'modified' labels) are dropped; images left with no target box are skipped.",
            "Each source keeps its own train / valid / test partition, so no test image is seen during training.",
            "Labels stay in YOLO format: class id plus box centre, width and height normalised to [0, 1].",
            "At training and inference time every image is letterboxed to 640x640 px; training adds mosaic, HSV colour jitter, "
            "translation, scaling and horizontal-flip augmentation.",
        ]:
            self.story.append(Paragraph("&#8226; " + step, self.styles["ReportBullet"]))
        self.story.append(Paragraph(
            "<b>Features and target.</b> The model learns its own visual features (convolutional feature maps) from the raw pixels; "
            "the targets are the annotated boxes and their class labels. The output used downstream is a list of "
            "(box, class, confidence) per frame.", self.styles["ReportBody"]))
        self.story.append(Paragraph("<b>Data limitations.</b>", self.styles["ReportBody"]))
        for lim in [
            "The images come from public datasets, not from the cameras the system would run on; the check on external Pakistani "
            "footage is qualitative only (no hand labels, so no mAP).",
            "Labels were not re-checked by hand; label noise in the sources passes into training.",
            "There is no emergency-vehicle class, so automatic emergency preemption from video is not possible (Chapter 8).",
            "The share of night, rain and fog scenes in the data was not measured, so accuracy in those conditions is unknown.",
        ]:
            self.story.append(Paragraph("&#8226; " + lim, self.styles["ReportBullet"]))

    def _add_chapter_5_model_training_and_overfitting(self) -> None:
        """Chapter 5: Model Training, Hyperparameters & Overfitting Analysis."""
        self.story.append(Paragraph("Chapter 5: Neural Object Detector Fine-Tuning &amp; Overfitting Analysis", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "For the perception engine, we selected the <b>YOLOv8n (Nano)</b> architecture, the smallest YOLOv8 variant "
            "(about 3.2 million parameters and 8.7 GFLOPs as published by Ultralytics). It uses a CSP-style backbone with C2f modules "
            "and a Path Aggregation Network (PAN-FPN) neck, which keeps inference cheap enough for real-time video."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        self.story.append(Paragraph("5.1 Training Hyperparameters &amp; Hardware Execution Setup", self.styles["ReportH2"]))
        p2 = (
            "Fine-tuning was executed using <code>scripts/train_detector.py</code> initialized from COCO pre-trained weights. "
            "Table 5.1 details the exact hyperparameters and execution environment."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        hp_table_data = [
            [
                Paragraph("Hyperparameter / Setting", self.styles["ReportTableCellHeader"]),
                Paragraph("Configured Value", self.styles["ReportTableCellHeader"]),
                Paragraph("Engineering Rationale", self.styles["ReportTableCellHeader"]),
            ],
            [
                Paragraph("<b>Base Architecture</b>", self.styles["ReportTableCellBold"]),
                Paragraph("YOLOv8n (Anchor-Free Decoupled)", self.styles["ReportTableCell"]),
                Paragraph("Decoupled head separates classification and bounding box regression tasks.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Input Image Resolution</b>", self.styles["ReportTableCellBold"]),
                Paragraph("640 &times; 640 pixels (Letterboxed)", self.styles["ReportTableCell"]),
                Paragraph("Preserves fine spatial features of distant vehicles without GPU memory exhaustion.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Training Epochs</b>", self.styles["ReportTableCellBold"]),
                Paragraph("50 Epochs (Patience = 20)", self.styles["ReportTableCell"]),
                Paragraph("Allows full loss convergence while early stopping prevents validation degradation.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Batch Size</b>", self.styles["ReportTableCellBold"]),
                Paragraph("16 Images / Batch", self.styles["ReportTableCell"]),
                Paragraph("Maintains stable gradient estimates across diverse batch augmentations.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Optimizer &amp; Momentum</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Ultralytics default (optimizer='auto')", self.styles["ReportTableCell"]),
                Paragraph("The trainer selects the optimizer and initial learning rate; weight decay is the Ultralytics default.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Learning Rate Schedule</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Cosine schedule (cos_lr=True), seed 42, AMP", self.styles["ReportTableCell"]),
                Paragraph("Smoothly decays learning rate to near-zero, enabling precise convergence in loss valleys.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Loss Function Components</b>", self.styles["ReportTableCellBold"]),
                Paragraph("CIoU Loss + DFL + BCE Classification", self.styles["ReportTableCell"]),
                Paragraph("Complete CIoU penalizes aspect ratio errors; DFL refines box edge boundaries.", self.styles["ReportTableCell"]),
            ],
        ]

        t_hp = Table(hp_table_data, colWidths=[140, 140, 224])
        t_hp.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.story.append(t_hp)
        self.story.append(Spacer(1, 10))

        self.story.append(Paragraph("5.2 Mathematical Formulation of Loss Functions", self.styles["ReportH2"]))
        p3 = (
            "The total objective loss <i>L</i><sub>total</sub> minimized during backpropagation is a weighted multi-task loss:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>L</i><sub>total</sub> = &lambda;<sub>box</sub> <i>L</i><sub>CIoU</sub> + "
            "&lambda;<sub>dfl</sub> <i>L</i><sub>DFL</sub> + &lambda;<sub>cls</sub> <i>L</i><sub>BCE</sub><br/>"
            "where &lambda;<sub>box</sub> = 7.5, &lambda;<sub>dfl</sub> = 1.5, and &lambda;<sub>cls</sub> = 0.5. "
            "The <b>Complete Intersection over Union (CIoU)</b> loss incorporates overlap area, central point distance, and aspect ratio consistency:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>L</i><sub>CIoU</sub> = 1 &minus; IoU + &rho;<sup>2</sup>(<i>b</i>, <i>b</i><sup><i>gt</i></sup>) / <i>c</i><sup>2</sup> + &alpha;<i>v</i><br/>"
            "where &rho;(<i>b, b<sup>gt</sup></i>) is Euclidean distance between box centroids, <i>c</i> is diagonal length of the smallest enclosing box, "
            "and <i>v</i> measures aspect ratio discrepancy (<i>v</i> = (4 / &pi;<sup>2</sup>) [arctan(<i>w</i><sup><i>gt</i></sup> / <i>h</i><sup><i>gt</i></sup>) &minus; arctan(<i>w</i> / <i>h</i>)]<sup>2</sup>). "
            "The <b>Distribution Focal Loss (DFL)</b> treats bounding box coordinates as continuous probability distributions, capturing edge uncertainty "
            "caused by motion blur and visual occlusion."
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

        self.story.append(Paragraph("5.3 Empirical Overfitting vs. Generalization Analysis", self.styles["ReportH2"]))
        det = vr.detection()
        p4 = (
            "A critical concern in deep learning evaluation is whether the model <b>overfits</b> (memorizes training images "
            "while failing on unseen data) or <b>underfits</b> (lacks the capacity to represent the classes). "
            "We checked this in two ways:<br/>"
            "<b>1. Training Curves:</b> The Ultralytics training and validation loss and mAP curves are saved in "
            "<code>reports/kaggle_training/results.png</code> and are shown in Studio 03. They are the place to inspect any late-epoch "
            "divergence between training and validation loss.<br/>"
            "<b>2. Held-Out Test Performance:</b> The strongest evidence against overfitting is performance on images never used in training. "
            f"On the independent test split the fine-tuned model reaches mAP@0.5 {det['finetuned_map50_7cls']:.3f} and "
            f"mAP@0.5:0.95 {det['finetuned_map50_95_7cls']:.3f} over all seven classes (Chapter 10). "
            "Because all test images come from the same public sources as the training images, this does not measure generalization "
            "to new cameras or cities (see Chapter 12)."
        )
        self.story.append(Paragraph(p4, self.styles["ReportBody"]))

    def _add_chapter_6_computer_vision_kinematics(self) -> None:
        """Chapter 6: CV Kinematics, IPM Metrology & Headway Tracking."""
        self.story.append(Paragraph("Chapter 6: Computer Vision Kinematics, IPM Metrology &amp; Headways", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "Detection bounding boxes alone are insufficient for traffic signal control. To reason about speeds, queue lengths, and headway clearance, "
            "OptiFlow converts 2D image coordinates into real-world metric space and maintains persistent object kinematic states."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        self.story.append(Paragraph("6.1 Planar Inverse Perspective Mapping (IPM) via 4-Point Homography", self.styles["ReportH2"]))
        p2 = (
            "Roadside cameras view traffic at an oblique downward angle, which causes strong perspective foreshortening: a car far from the camera "
            "moves fewer pixels per second than the same car close to it. OptiFlow maps image points onto the road plane in "
            "<code>src/analysis/ipm.py</code>. Four image points and their corresponding ground-plane positions in metres define a 3&times;3 "
            "homography <b>H</b>, which is computed with OpenCV's <code>cv2.getPerspectiveTransform</code> from exactly these four point pairs:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;[<i>X, Y, 1</i>]<sup><i>T</i></sup> ~ <b>H</b> [<i>u, v, 1</i>]<sup><i>T</i></sup><br/>"
            "Each vehicle's ground-contact point (bottom centre of its bounding box) is mapped through <b>H</b>, so distances and speeds are "
            "computed in metres. <code>src/analysis/ipm_calibration.py</code> can store per-approach 4-point calibrations, and Studio 01 has "
            "a calibration panel (4 road points forming a measured rectangle, saved per source). Without it a heuristic ground plane scaled to the frame is used and the values are approximate."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        self.story.append(Paragraph("6.2 Multi-Object Tracking &amp; Kinematic State Estimation", self.styles["ReportH2"]))
        p3 = (
            "Vehicle identities are maintained across frames by ByteTrack, run through Ultralytics (<code>tracker=\"bytetrack.yaml\"</code> in "
            "<code>src/inference/analyze_video.py</code>). ByteTrack uses its own internal Kalman filter to predict box motion and associates "
            "both high- and low-confidence detections, which helps keep identities through short occlusions.<br/>"
            "Speed is estimated separately, on the ground plane, by a 4-state constant-velocity Kalman filter in "
            "<code>src/analysis/kalman.py</code> (used by <code>src/analysis/kinematics.py</code>). The state vector is:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<b>x</b> = [<i>X, Y, V<sub>x</sub>, V<sub>y</sub></i>]<sup><i>T</i></sup><br/>"
            "where (<i>X, Y</i>) is the ground position in metres and (<i>V<sub>x</sub>, V<sub>y</sub></i>) the velocity in m/s. "
            "Process noise follows the discrete white-noise-acceleration model, and the filter handles irregular frame intervals through &Delta;<i>t</i>. "
            "A unit test checks the benefit: with the old flat pixel scale a 36 km/h car read 7.4 km/h far from the camera and 22.9 km/h near it, "
            "whereas homography plus Kalman filtering reads 36.0 km/h at both distances."
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

        self.story.append(Paragraph("6.3 Kinematic Velocity Decomposition &amp; Queue Isolation", self.styles["ReportH2"]))
        p4 = (
            "A common failure mode in naive systems is counting moving vehicles as queued traffic. OptiFlow classifies each tracked vehicle by "
            "its Kalman-filtered ground speed:<br/>"
            f"&nbsp;&nbsp;&nbsp;&nbsp;HALTED: <i>v</i> &lt; {HALTED_KMH:.0f} km/h (held for at least {HALT_HOLD_S:.1f} s); "
            f"CREEPING: {HALTED_KMH:.0f}-{FLOWING_KMH:.0f} km/h; FLOWING: <i>v</i> &ge; {FLOWING_KMH:.0f} km/h<br/>"
            "Only HALTED vehicles inside the approach region count toward the standing queue; the hold time acts as hysteresis against "
            "speed jitter. Vehicles moving through a green light are counted as throughput, not queue."
        )
        self.story.append(Paragraph(p4, self.styles["ReportBody"]))

        self.story.append(Paragraph("6.4 Discharge Headway &amp; Saturation Flow Estimation", self.styles["ReportH2"]))
        p5 = (
            f"Textbook signal timing assumes a fixed saturation flow (the HCM base value, <i>S</i> = {config.SATURATION_FLOW:.0f} PCU/hr/lane), "
            "but the real value depends on the site and on driver behaviour. In <code>src/analysis/saturation.py</code>, "
            "OptiFlow records stop-line passage timestamps <i>t<sub>k</sub></i> for discharging vehicles. Headways <i>h<sub>k</sub></i> = <i>t<sub>k</sub></i> &minus; <i>t</i><sub><i>k</i>&minus;1</sub> are used only from "
            "the fourth queued vehicle onward (start-up lost time affects the first three) and only when they fall in a plausible range. "
            "The headway is smoothed with an exponential moving average and converted to a saturation flow:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>h</i><sub>s</sub> &larr; &alpha; <i>h</i><sub>meas</sub> + (1 &minus; &alpha;) <i>h</i><sub>s</sub>, "
            "&nbsp;&nbsp;<i>S</i><sub>calib</sub> = 3600 / <i>h</i><sub>s</sub>"
        )
        self.story.append(Paragraph(p5, self.styles["ReportBody"]))

    def _add_chapter_7_civil_traffic_engineering(self) -> None:
        """Chapter 7: Civil Traffic Engineering, PCU Dynamics & Webster."""
        self.story.append(Paragraph("Chapter 7: Civil Traffic Engineering, PCU Dynamics &amp; Webster Optimization", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "Signal timing in OptiFlow follows classical traffic engineering methods: Passenger Car Units, Webster's optimum cycle and "
            "Webster's delay model, with saturation flow taken from the Highway Capacity Manual base value unless it is estimated on site. "
            "This chapter details the demand formulation, the timing algorithms, and the experiment that tested the PCU factors."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        pcu_h = vr.pcu_headline()
        lit = pcu_h["literature_pcu"]
        eff = pcu_h["effective_pcu"]
        self.story.append(Paragraph("7.1 Passenger Car Unit (PCU) Normalization &amp; SUMO Experiment", self.styles["ReportH2"]))
        p2 = (
            "Heavy vehicles occupy more road space and accelerate more slowly than cars, while motorcycles can filter between lanes. "
            "In <code>src/analysis/pcu.py</code>, OptiFlow converts vehicle counts into equivalent PCUs:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>Q</i><sub>PCU</sub> = &sum; <i>N<sub>c</sub></i> &middot; <i>f</i><sub>PCU</sub>(<i>c</i>)<br/>"
            f"The factors are literature values (motorcycle {lit['motorcycle']:.1f}, car {lit['car']:.1f}, autorickshaw {lit['autorickshaw']:.1f}, "
            f"bus {lit['bus']:.1f}, truck {lit['truck']:.1f}); <code>src/config.py</code> marks them as not verified against the IRC:106-1990 text.<br/>"
            "<b>SUMO experiment:</b> To test whether PCU weighting actually helps, we first measured discharge headways for each vehicle type in SUMO. "
            f"This gave effective PCUs of about bus {eff['bus']:.2f}, truck {eff['truck']:.2f}, motorcycle {eff['motorcycle']:.2f} and "
            f"autorickshaw {eff['autorickshaw']:.2f}, with a saturation flow of about {pcu_h['saturation_flow_veh_h_lane']:.0f} veh/h/lane. "
            "We then ran Webster plans built from naive counts, literature PCUs and calibrated PCUs on the same mixed traffic with paired seeds. "
            f"Relative to naive counting, the literature-PCU plan changed average delay by <b>{vr.pct(pcu_h['literature_vs_naive_pct'])}</b> "
            f"and the calibrated-PCU plan by <b>{vr.pct(pcu_h['calibrated_vs_naive_pct'])}</b>. "
            "The conclusion is that PCU weighting improves timing only when the factors are calibrated to local discharge behaviour; "
            "uncalibrated literature factors can make the plan worse."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        self.story.append(Paragraph("7.2 Webster's Optimum Cycle Length &amp; Proportional Green Split", self.styles["ReportH2"]))
        p3 = (
            "OptiFlow implements Webster's delay-minimizing formulation in <code>src/decision/webster.py</code>. The critical phase flow ratio "
            "is defined as <i>y<sub>i</sub></i> = <i>q<sub>i</sub></i> / <i>S<sub>i</sub></i>, where <i>q<sub>i</sub></i> is arrival flow rate (PCU/hr) "
            "and <i>S<sub>i</sub></i> is saturation flow rate. The intersection critical flow ratio is <i>Y</i> = &Sigma;<sub><i>i</i>=1</sub><sup><i>N</i></sup> <i>y<sub>i</sub></i>. Total intersection lost "
            f"time is <i>L</i> = &Sigma; <i>l<sub>i</sub></i> with {config.LOST_TIME_PER_PHASE:.0f} s lost per phase. Optimal cycle length <i>C</i><sub>0</sub> is derived by minimizing aggregate delay:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>C</i><sub>0</sub> = (1.5 <i>L</i> + 5) / (1 - <i>Y</i>)<br/>"
            "Effective green time is partitioned in direct proportion to phase critical flow ratios:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>g<sub>i</sub></i> = (<i>C</i><sub>0</sub> - <i>L</i>) &middot; (<i>y<sub>i</sub></i> / <i>Y</i>)<br/>"
            f"Greens are clamped to {config.MIN_GREEN:.0f}-{config.MAX_GREEN:.0f} s and the cycle to {config.MIN_CYCLE:.0f}-{config.MAX_CYCLE:.0f} s."
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

        self.story.append(Paragraph("7.3 Webster Delay Model", self.styles["ReportH2"]))
        p4 = (
            "To compare plans, OptiFlow computes Webster's (1958) average delay per approach in <code>src/decision/delay.py</code>:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>d</i> = <i>C</i>(1 - &lambda;)<sup>2</sup> / [2(1 - min(1, <i>x</i>)&lambda;)] + "
            "<i>x</i><sup>2</sup> / [2<i>q</i>(1 - <i>x</i>)]<br/>"
            "where &lambda; = <i>g</i>/<i>C</i> is the green ratio, <i>q</i> the arrival flow and <i>x</i> = <i>q</i> / (&lambda;<i>s</i>) the degree "
            "of saturation. The first term is uniform delay and the second is random overflow delay; approaches with <i>x</i> &ge; 1 are flagged as "
            "oversaturated. The flow-weighted average over approaches gives the intersection delay."
        )
        self.story.append(Paragraph(p4, self.styles["ReportBody"]))

        self.story.append(Paragraph("7.4 Three-Regime Optimiser for Near-Capacity and Oversaturated Demand", self.styles["ReportH2"]))
        p5 = (
            "As the critical flow ratio approaches capacity (<i>Y</i> &rarr; 1.0), Webster's denominator collapses and the formula demands very long or "
            "negative cycles. <code>src/decision/dual_regime.py</code> therefore switches between three regimes: "
            "Regime 1 (<i>Y</i> &lt; 0.85) uses the standard Webster cycle and splits; Regime 2 (0.85 &le; <i>Y</i> &lt; 0.95) stretches the cycle and "
            "equalizes degree of saturation across phases; Regime 3 (<i>Y</i> &ge; 0.95) locks the cycle at "
            f"<i>C</i><sub>max</sub> = {config.MAX_CYCLE:.0f} s, gives the bottleneck approach priority to flush its standing queue, "
            "and meters non-critical approaches to limit spillback into the junction."
        )
        self.story.append(Paragraph(p5, self.styles["ReportBody"]))

    def _add_chapter_8_safety_governance_failsafe(self) -> None:
        """Chapter 8: Safety Governance, NEMA Dual-Ring & Fail-Safe Fallback."""
        self.story.append(Paragraph("Chapter 8: Safety Governance, NEMA Dual-Ring Interlocks &amp; Fail-Safe Fallback", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "Safety is the primary requirement of traffic control. No gain in efficiency can justify a controller that "
            "allows conflicting movements or leaves an intersection unprotected when the software fails."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        cl = vr.clearance()
        self.story.append(Paragraph("8.1 ITE Kinematic Dilemma Zone Protection (Yellow &amp; All-Red Intervals)", self.styles["ReportH2"]))
        p2 = (
            "When a signal switches from green to yellow, an approaching driver must either stop safely or clear the intersection. If the yellow interval "
            "is too short, a driver traveling at design speed <i>v</i><sub>0</sub> is trapped in a <b>Type II Dilemma Zone</b> where stopping distance <i>X<sub>s</sub></i> exceeds clearing "
            "distance <i>X<sub>c</sub></i>. <code>src/decision/clearance.py</code> computes the Institute of Transportation Engineers (ITE) change and clearance intervals:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>y</i> = <i>t<sub>r</sub></i> + <i>v</i><sub>0</sub> / (2<i>a</i> + 2<i>gG</i>) &nbsp;&nbsp;&nbsp;&nbsp;and&nbsp;&nbsp;&nbsp;&nbsp; "
            "<i>r</i> = (<i>W</i> + <i>L</i>) / <i>v</i><sub>0</sub><br/>"
            f"where <i>t<sub>r</sub></i> = {clr.REACTION_TIME_S:.1f} s is perception-reaction time, <i>a</i> = {clr.COMFORT_DECEL_MPS2:.2f} m/s<sup>2</sup> is comfortable "
            f"deceleration, <i>G</i> is approach grade, <i>W</i> is the crossing width and <i>L</i> = {clr.DESIGN_VEHICLE_LENGTH_M:.1f} m is the design vehicle length. "
            f"At 50 km/h on a level approach this gives a yellow of {cl['yellow_s']:.2f} s and, for a 20 m crossing, an all-red of {cl['all_red_s']:.2f} s; "
            f"protected left turns use {cl['left_yellow_s']:.1f} s / {cl['left_all_red_s']:.2f} s. These intervals are used by the NEMA dual-ring controller, "
            "the actuator, the fail-safe, emergency preemption and the live policy. Preemption never shortens a yellow below 3 s (MUTCD minimum). "
            "In the actuated controller the rule order is min-green, rest-in-green, max-out, dilemma-zone extension, gap-out; because max-out is "
            "checked before the dilemma-zone extension, an extension can never push a green beyond its maximum."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        self.story.append(Paragraph("8.2 NEMA TS 2 Dual-Ring 8-Phase Barrier Controller", self.styles["ReportH2"]))
        p3 = (
            "Instead of a simple sequential 4-stage cycle, OptiFlow implements the <b>NEMA TS 2 dual-ring 8-phase</b> structure "
            "(<code>src/decision/nema_dual_ring.py</code>). Ring 1 runs phases 1-4 and Ring 2 runs phases 5-8; each ring has protected left-turn "
            "phases and through phases, separated by two barriers (north-south movements before barrier 1, east-west movements before barrier 2). "
            "Compatible movements in the two rings (for example the Phase 2 and Phase 6 through movements) run at the same time, and neither ring "
            "may cross a barrier until both rings have finished their phases on that side, so conflicting movements are never green together. "
            "Preemption uses each phase's configured yellow and all-red intervals."
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

        self.story.append(Paragraph("8.3 Perception Watchdog &amp; Fail-Safe Fallback", self.styles["ReportH2"]))
        p4 = (
            "Adaptive control depends on the camera. <code>src/decision/fail_safe.py</code> implements a software watchdog that monitors the video "
            "feed: if no frame heartbeat arrives within its timeout (2.0 s by default), or the image looks blacked out or occluded, the controller "
            "moves to a safe pre-timed fixed-cycle plan, using full yellow and all-red clearance rather than switching instantly. When a healthy "
            "perception stream returns, it recovers automatically. This is a software fallback inside the controller; OptiFlow does not include "
            "a hardware conflict monitor."
        )
        self.story.append(Paragraph(p4, self.styles["ReportBody"]))

    def _add_chapter_9_reinforcement_learning_and_arterial(self) -> None:
        """Chapter 9: Reinforcement Learning and Arterial Corridor Coordination."""
        self.story.append(Paragraph("Chapter 9: Deep Reinforcement Learning (PPO) &amp; Arterial Coordination", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "Beyond Webster optimization, OptiFlow explores two further control approaches: Deep Reinforcement Learning (RL) "
            "for a single intersection, and offset coordination for a multi-intersection arterial corridor."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        self.story.append(Paragraph("9.1 Proximal Policy Optimization (PPO) Agent", self.styles["ReportH2"]))
        p2 = (
            "In <code>src/rl/train.py</code>, OptiFlow trains a Stable-Baselines3 PPO agent (MlpPolicy actor-critic) on the SUMO intersection "
            "environment in <code>src/sumo/env.py</code>. Every 5 s of simulated time the agent chooses a discrete action: keep the current green "
            "or switch phase (switches pass through yellow and respect a minimum green). The observation is either a basic 6-feature vector "
            "(four halting queues, current phase, elapsed green) or a rich 12-feature vector that adds vehicle counts, vehicles waiting to enter "
            "and a can-switch flag. With the delay reward the agent is penalized by the vehicle-seconds of delay accrued during each step:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>R<sub>t</sub></i> = &minus;(1 / 100) &Sigma;<sub>&tau; in step <i>t</i></sub> (halting vehicles<sub>&tau;</sub> + vehicles waiting to depart<sub>&tau;</sub>)<br/>"
            "This is the integrand of the evaluation metric, so the agent optimizes what it is judged on. "
            "PPO bounds policy updates with its clipped surrogate objective (<i>L</i><sup>CLIP</sup>, clip range 0.2), which keeps training stable. "
            "Chapter 10 reports how the trained policy compares with Fixed-Time control."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        cor = vr.corridor_headline()
        off = cor["offsets_s"]
        offsets_txt = ", ".join(f"{j} {v:.0f} s" for j, v in off.items())
        self.story.append(Paragraph("9.2 Green-Wave Offsets &amp; Robertson Platoon Dispersion", self.styles["ReportH2"]))
        p3 = (
            "Studio 07 (<code>src/decision/corridor_coordinator.py</code>) coordinates a three-junction arterial. All junctions share a "
            f"common cycle of {cor['cycle_s']:.0f} s, and green-wave offsets are computed from link distance <i>d</i> and progression speed <i>v</i> as "
            f"&theta; = (<i>d</i> / <i>v</i>) mod <i>C</i>, giving {offsets_txt}. The module also computes progression bandwidth and predicts how "
            "a platoon spreads out between junctions with Robertson's recursive platoon dispersion model:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>q</i><sub>d</sub>(<i>t</i>) = <i>F</i> &middot; <i>q</i><sub>u</sub>(<i>t</i> - <i>T</i>&prime;) + "
            "(1 - <i>F</i>) &middot; <i>q</i><sub>d</sub>(<i>t</i> - 1)<br/>"
            "where <i>F</i> = 1 / (1 + &alpha;&beta;<i>T</i>) is the smoothing factor, <i>T</i> the link travel time and <i>T</i>&prime; = &beta;<i>T</i>, "
            "with the standard values &alpha; = 0.35 and &beta; = 0.8. The offsets favour one progressed direction; the opposite direction "
            "benefits less, which Chapter 10 quantifies."
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

    def _add_chapter_10_experimental_results_sumo(self) -> None:
        """Chapter 10: Experimental Results and SUMO Simulation Validation."""
        self.story.append(Paragraph("Chapter 10: Experimental Results &amp; Digital Twin SUMO Validation", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        det = vr.detection()
        cnt = vr.counting()
        cell = self.styles["ReportTableCell"]
        cellb = self.styles["ReportTableCellBold"]
        head = self.styles["ReportTableCellHeader"]

        p1 = (
            "OptiFlow was evaluated through offline experiments on object detection accuracy and vehicle counting, and through closed-loop "
            "microscopic traffic simulation in Eclipse SUMO via TraCI with paired random seeds."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        self.story.append(Paragraph("10.1 Object Detection Benchmark: COCO Baseline vs. Fine-Tuned OptiFlow", self.styles["ReportH2"]))
        fair = ", ".join(det["fair_classes"])
        n_fair = len(det["fair_classes"])
        p2 = (
            f"We evaluated the fine-tuned 7-class YOLOv8n detector on the independent {cnt['images']}-image test split "
            f"({cnt['gt_boxes']:,} ground-truth boxes). The COCO pre-trained YOLOv8n cannot detect autorickshaws, vans or tractors, so a fair "
            f"comparison uses only the {n_fair} classes both models share ({fair}). Table 10.1 details the results."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        eval_table_data = [
            [
                Paragraph("Model", head),
                Paragraph("Classes Evaluated", head),
                Paragraph("mAP@0.5", head),
                Paragraph("mAP@0.5:0.95", head),
                Paragraph("Notes", head),
            ],
            [
                Paragraph("<b>COCO Baseline (yolov8n)</b>", cellb),
                Paragraph(f"{n_fair} shared classes ({fair})", cell),
                Paragraph(f"{det['coco_map50_4cls']:.3f}", cell),
                Paragraph(f"{det['coco_map50_95_4cls']:.3f}", cell),
                Paragraph("Zero-shot; has no autorickshaw, van or tractor class.", cell),
            ],
            [
                Paragraph("<b>OptiFlow Fine-Tuned</b>", cellb),
                Paragraph(f"{n_fair} shared classes ({fair})", cell),
                Paragraph(f"<b>{det['finetuned_map50_4cls']:.3f}</b>", cellb),
                Paragraph(f"<b>{det['finetuned_map50_95_4cls']:.3f}</b>", cellb),
                Paragraph(f"Fair comparison: {det['delta_map50_4cls']:+.3f} mAP@0.5 over the COCO baseline.", cell),
            ],
            [
                Paragraph("<b>OptiFlow Fine-Tuned</b>", cellb),
                Paragraph("All 7 classes", cell),
                Paragraph(f"<b>{det['finetuned_map50_7cls']:.3f}</b>", cellb),
                Paragraph(f"<b>{det['finetuned_map50_95_7cls']:.3f}</b>", cellb),
                Paragraph("Includes the regional classes the baseline cannot detect.", cell),
            ],
        ]

        t_eval = Table(eval_table_data, colWidths=[110, 110, 60, 74, 150])
        t_eval.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.story.append(t_eval)
        self.story.append(Spacer(1, 8))

        per_class = sorted(det["per_class"], key=lambda c: c["ap50"], reverse=True)
        per_class_txt = "; ".join(f"{c['name'].capitalize()}: {c['ap50']:.3f}" for c in per_class)
        if det.get("precision_7cls") is not None:
            pr_txt = "; ".join(f"{c['name'].capitalize()}: P {c['precision']:.3f} / R {c['recall']:.3f}"
                               for c in det["per_class"] if "precision" in c)
            self.story.append(Paragraph(
                f"<b>Precision and recall (fine-tuned model, all 7 classes, test split):</b> precision "
                f"<b>{det['precision_7cls']:.3f}</b> (of the vehicles the model reports, this share is correct) and recall "
                f"<b>{det['recall_7cls']:.3f}</b> (this share of the real vehicles is found). Per class: {pr_txt}. "
                "Motorcycles and trucks are the weakest classes.", self.styles["ReportBody"]))
        p3 = (
            f"<b>Per-Class AP@0.5 (Fine-Tuned Model):</b> {per_class_txt}.<br/>"
            f"<b>Vehicle Counting Accuracy (Analysis Layer):</b> On {cnt['images']} test images with {cnt['gt_boxes']:,} ground-truth vehicles, "
            f"the per-image count has a Mean Absolute Error (MAE) of <b>{cnt['mae']:.3f} vehicles/image</b>, an RMSE of {cnt['rmse']:.3f}, "
            f"R&sup2; = {cnt['r2']:.3f}, Pearson <i>r</i> = {cnt['pearson_r']:.3f}, and an exact-count match rate of <b>{cnt['exact_match_pct']:.1f}%</b>. "
            f"The mean bias is {cnt['bias']:+.3f} vehicles/image (positive means the detector over-counts)."
        )
        self.story.append(Paragraph(p3, self.styles["ReportBody"]))

        paired = vr.rl_paired()
        controllers: List[str] = []
        seeds = set()
        for sc in paired:
            for ctrl, r in paired[sc].items():
                seeds.add(r["n_seeds"])
                if ctrl not in controllers:
                    controllers.append(ctrl)
        seeds_txt = "/".join(str(n) for n in sorted(seeds))
        self.story.append(Paragraph("10.2 Single-Intersection Signal Control in Eclipse SUMO", self.styles["ReportH2"]))
        p4 = (
            "We ran closed-loop simulations in Eclipse SUMO comparing Fixed-Time control with "
            + ", ".join(controllers)
            + f" under {' and '.join(paired)} demand. Every controller was run on the same {seeds_txt} paired seeds with Bernoulli vehicle "
            f"arrivals. Delay is measured as {vr.rl_metric()}, so vehicles that never finish their trip are still counted. "
            "An earlier evaluator was biased (it sampled throughput once per 5 s step and divided waiting time by arrivals); "
            "all numbers below use the corrected metric. Table 10.2 presents the paired comparison against Fixed-Time."
        )
        self.story.append(Paragraph(p4, self.styles["ReportBody"]))

        sim_table_data = [
            [
                Paragraph("Scenario", head),
                Paragraph("Controller", head),
                Paragraph("Fixed-Time Delay (s/veh)", head),
                Paragraph("Controller Delay (s/veh)", head),
                Paragraph("Delay Change vs Fixed-Time", head),
                Paragraph("95% CI of Reduction (s)", head),
            ]
        ]
        for sc in paired:
            for ctrl, r in paired[sc].items():
                lo, hi = r["ci95_abs"]
                sim_table_data.append([
                    Paragraph(f"<b>{sc.capitalize()} Demand</b>", cellb),
                    Paragraph(ctrl, cell),
                    Paragraph(f"{r['baseline_mean']:.1f}", cell),
                    Paragraph(f"{r['controller_mean']:.1f}", cell),
                    Paragraph(f"<b>{vr.pct(-r['pct_reduction'])}</b>", cellb),
                    Paragraph(f"[{lo:.1f}, {hi:.1f}]", cell),
                ])

        t_sim = Table(sim_table_data, colWidths=[80, 90, 80, 80, 84, 90])
        t_sim.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        self.story.append(t_sim)
        self.story.append(Spacer(1, 6))
        self.story.append(Paragraph(
            "A negative delay change means less delay than Fixed-Time; a confidence interval of the reduction that excludes zero "
            "indicates a significant difference. In plain language:",
            self.styles["ReportBody"],
        ))
        for sentence in self._rl_sentences():
            self.story.append(Paragraph(f"&bull; {sentence}", self.styles["ReportBullet"]))

        cor = vr.corridor_headline()
        lo_tt, hi_tt = cor["travel_time_ci95_abs"]
        self.story.append(Paragraph("10.3 Arterial Corridor Coordination in Eclipse SUMO", self.styles["ReportH2"]))
        p5 = (
            f"On the three-junction SUMO arterial ({cor['cycle_s']:.0f} s common cycle, {cor['n_seeds']} paired seeds), green-wave offsets were "
            "compared with simultaneous offsets (all junctions turning green together). At design demand "
            f"(v/c {cor['design_v_over_c']:.2f}) the progressed direction saw a <b>{cor['travel_time_reduction_pct']:.1f}%</b> reduction in travel time "
            f"(95% CI of the reduction {lo_tt:.1f} to {hi_tt:.1f} s) and a <b>{cor['stops_reduction_pct']:.1f}%</b> reduction in stops per vehicle. "
            f"The opposite direction saw a {cor['opposite_direction_travel_time_reduction_pct']:.1f}% travel-time reduction against simultaneous "
            "offsets, but more stops than with random offsets, so the green wave is a trade-off between directions. "
            f"Under oversaturated demand (v/c {cor['oversaturated_v_over_c']:.2f}) the progressed-direction travel time still fell by "
            f"{cor['oversaturated_travel_time_reduction_pct']:.1f}%."
        )
        self.story.append(Paragraph(p5, self.styles["ReportBody"]))

    def _add_chapter_11_operations_hub_and_edge_deployment(self) -> None:
        """Chapter 11: Operations Hub & Edge Hardware Constraints."""
        self.story.append(Paragraph("Chapter 11: Operations Dashboard &amp; Edge Hardware Constraints", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "OptiFlow includes an operations dashboard built on Streamlit (<code>app/streamlit_app.py</code>) with seven studio pages. "
            "It provides video and IP-camera analysis views, ground-plane speed and queue readouts, Webster plan comparisons, the NEMA "
            "dual-ring visualizer, the SUMO RL twin, corridor coordination, and light and dark display themes."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

        self.story.append(Paragraph("11.1 Processing Pipeline &amp; Edge Viability", self.styles["ReportH2"]))
        p2 = (
            "Real-time operation at 30 FPS leaves a budget of about 33 ms per frame for the whole pipeline. Table 11.1 lists the stages that "
            "share this budget and the module that implements each one. We have not benchmarked per-stage latency, and the system has not been "
            "run on embedded edge hardware such as an NVIDIA Jetson; profiling on the target device is listed as future work in Chapter 12."
        )
        self.story.append(Paragraph(p2, self.styles["ReportBody"]))

        latency_table_data = [
            [
                Paragraph("Pipeline Stage", self.styles["ReportTableCellHeader"]),
                Paragraph("Execution Module / File", self.styles["ReportTableCellHeader"]),
                Paragraph("Implementation Notes", self.styles["ReportTableCellHeader"]),
            ],
            [
                Paragraph("<b>1. Frame Decode</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<code>src/inference/analyze_video.py</code>", self.styles["ReportTableCell"]),
                Paragraph("OpenCV video / camera capture.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>2. YOLOv8n Detection + ByteTrack</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<code>models/yolov8n_traffic_best.pt</code>", self.styles["ReportTableCell"]),
                Paragraph("Ultralytics <code>model.track</code> with <code>bytetrack.yaml</code>; no separate Re-ID network.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>3. Metric IPM Homography</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<code>src/analysis/ipm.py</code>", self.styles["ReportTableCell"]),
                Paragraph("Homography computed once; each point is one 3&times;3 matrix multiplication.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>4. Kalman Speed + Queue State</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<code>src/analysis/kalman.py</code>, <code>kinematics.py</code>", self.styles["ReportTableCell"]),
                Paragraph("4-state filter per track; small fixed-size matrices.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>5. Webster &amp; NEMA State Logic</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<code>src/decision/webster.py</code>, <code>nema_dual_ring.py</code>", self.styles["ReportTableCell"]),
                Paragraph("Closed-form timing equations and a finite state machine.", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>6. Telemetry Persistence</b>", self.styles["ReportTableCellBold"]),
                Paragraph("<code>src/db/database.py</code>", self.styles["ReportTableCell"]),
                Paragraph("SQLite in Write-Ahead Logging (WAL) mode.", self.styles["ReportTableCell"]),
            ],
        ]

        t_lat = Table(latency_table_data, colWidths=[140, 170, 194])
        t_lat.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.story.append(t_lat)
        self.story.append(Spacer(1, 10))

    def _add_chapter_12_discussion_limitations_conclusion(self) -> None:
        """Chapter 12: Discussion, Limitations and Future Work."""
        self.story.append(Paragraph("Chapter 12: Discussion, Limitations &amp; Future Research Roadmaps", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        det = vr.detection()
        cor = vr.corridor_headline()
        pcu_h = vr.pcu_headline()
        p0 = (
            "The experiments support three findings. First, fine-tuning on regional data clearly improves detection: on the classes both models "
            f"share, mAP@0.5 rose from {det['coco_map50_4cls']:.3f} to {det['finetuned_map50_4cls']:.3f}. Second, green-wave coordination gave "
            f"a large benefit in simulation ({cor['travel_time_reduction_pct']:.1f}% less travel time in the progressed direction at design demand). "
            "Third, engineering parameters must be calibrated: literature PCU factors changed delay by "
            f"{vr.pct(pcu_h['literature_vs_naive_pct'])} relative to naive counting, while calibrated factors matched it. "
            "The single-intersection results against Fixed-Time control are reported exactly as measured:"
        )
        self.story.append(Paragraph(p0, self.styles["ReportBody"]))
        for sentence in self._rl_sentences():
            self.story.append(Paragraph(f"&bull; {sentence}", self.styles["ReportBullet"]))

        p1 = (
            "Current limitations and future work:<br/>"
            "<b>1. Simulation, not field validation:</b> All control results come from SUMO. OptiFlow has not been deployed at a real intersection, "
            "and per-stage latency on edge hardware has not been measured.<br/>"
            "<b>2. Camera calibration:</b> Metric speeds and queue lengths are only as accurate as the four surveyed points. Studio 01 has a "
            "calibration panel, but speed accuracy on real footage has not been measured against radar or GPS.<br/>"
            "<b>3. Local PCU calibration:</b> The PCU experiment shows that factors must be measured from local discharge headways before they are used "
            "for timing.<br/>"
            "<b>4. Weather and visibility:</b> Dense fog, heavy rain and night glare reduce detection confidence. Sensor fusion with radar is a "
            "possible extension.<br/>"
            "<b>5. Connected vehicles and multi-agent control:</b> Studio 07 coordinates the corridor with analytical offsets. V2X data and "
            "multi-agent RL could let neighbouring controllers negotiate green waves dynamically."
        )
        self.story.append(Paragraph(p1, self.styles["ReportBody"]))

    def _add_chapter_13_references_and_signoff(self) -> None:
        """Chapter 13: References and Formal Submission Signoff."""
        self.story.append(Paragraph("Chapter 13: Submission Sign-off &amp; References", self.styles["ReportH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        refs = [
            "[1] F. V. Webster, 'Traffic Signal Settings,' Road Research Technical Paper No. 39, Road Research Laboratory, HMSO, London, 1958.",
            "[2] Transportation Research Board, 'Highway Capacity Manual (HCM 2010 / HCM 6th Edition),' National Academies of Sciences, Washington, D.C.",
            "[3] National Electrical Manufacturers Association, 'NEMA Standards Publication TS 2-2016: Traffic Controller Assemblies with NTCIP Requirements,' Rosslyn, VA, 2016.",
            "[4] Institute of Transportation Engineers, 'Traffic Engineering Handbook, 7th Edition,' John Wiley &amp; Sons, 2016.",
            "[5] Indian Roads Congress, 'IRC:106-1990: Guidelines for Capacity of Urban Roads in Plain Areas,' New Delhi, 1990.",
            "[6] Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, 'ByteTrack: Multi-Object Tracking by Associating Every Detection Box,' ECCV, 2022.",
            "[7] J. Schulman, F. Wolski, P. Dhariwal, A. Radford, and O. Klimov, 'Proximal Policy Optimization Algorithms,' arXiv:1707.06347, 2017.",
            "[8] P. A. Lopez, M. Behrisch, L. Bieker-Walz, J. Erdmann, Y. P. Flotterod, R. Hilbrich, et al., 'Microscopic Traffic Simulation using SUMO,' IEEE ITSC, 2018.",
        ]
        for ref in refs:
            self.story.append(Paragraph(ref, self.styles["ReportBullet"]))

        self.story.append(Spacer(1, 14))
        self.story.append(Paragraph("<b>FORMAL SUBMISSION &amp; EXAMINATION SIGN-OFF MATRIX</b>", self.styles["ReportH3"]))
        self.story.append(Spacer(1, 6))

        signoff_table_data = [
            [
                Paragraph("Project Component", self.styles["ReportTableCellHeader"]),
                Paragraph("Student Signatory &amp; Roll Number", self.styles["ReportTableCellHeader"]),
                Paragraph("Submission Status", self.styles["ReportTableCellHeader"]),
                Paragraph("Evaluation Signature", self.styles["ReportTableCellHeader"]),
            ],
            [
                Paragraph("<b>Computer Vision, IPM &amp; Metrology</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Zubair (24i-3142)", self.styles["ReportTableCell"]),
                Paragraph("Submitted for evaluation", self.styles["ReportTableCell"]),
                Paragraph("_____________________", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Actuation, Webster &amp; Safety Governance</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Tawassul (24i-3100)", self.styles["ReportTableCell"]),
                Paragraph("Submitted for evaluation", self.styles["ReportTableCell"]),
                Paragraph("_____________________", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Reinforcement Learning, SUMO &amp; Telemetry</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Samiullah (24i-3070)", self.styles["ReportTableCell"]),
                Paragraph("Submitted for evaluation", self.styles["ReportTableCell"]),
                Paragraph("_____________________", self.styles["ReportTableCell"]),
            ],
            [
                Paragraph("<b>Faculty Project Supervisor</b>", self.styles["ReportTableCellBold"]),
                Paragraph("Department of AI &amp; CS", self.styles["ReportTableCell"]),
                Paragraph("Pending faculty evaluation", self.styles["ReportTableCell"]),
                Paragraph("_____________________", self.styles["ReportTableCell"]),
            ],
        ]

        t_sign = Table(signoff_table_data, colWidths=[130, 120, 134, 120])
        t_sign.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.story.append(t_sign)


def main() -> None:
    """Generate the comprehensive final project report PDF."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    generator = FinalProjectReportGenerator(OUTPUT_PDF_PATH)
    generator.build_report()
    print(f"Successfully generated: {OUTPUT_PDF_PATH}")


if __name__ == "__main__":
    main()
