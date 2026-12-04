"""OptiFlow ITS - Industrial-Grade Architectural Specification & Non-Toy Systems Defense Whitepaper.

Layout:
- Strictly Monochrome / Black & White palette (zero decorative color tints)
- Times New Roman typography hierarchy (16pt Title, 14pt H2, 13pt H3, 12pt Body)
- Comprehensive comparative analysis: 10 Architectural Differentiators (Toy vs Industrial)
- Complete subsystem breakdown across all 7 operational studios
- Formulations: 4-point homography, 4-state Kalman, Webster divergence, ITE clearance, Robertson dispersion, PPO clipping
- 20 Examiner/Senior Viva Defense questions & answers
- Two-pass NumberedCanvas for 'Page X of Y' dynamic stamping

Every result number is read at build time from src.reports.verified_results
(reports/results_summary.json); design constants are read from the modules
that use them. Do not type result numbers into this file.
"""

from __future__ import annotations

import os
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
from src.reports import verified_results as vr
from src.reports.fonts import register_unicode_fonts  # noqa: E402

register_unicode_fonts()  # Greek symbols (α, θ, σ) need TrueType fonts


OUTPUT_DIR = config.ROOT / "reports"
OUTPUT_PDF_PATH = OUTPUT_DIR / "OptiFlow_Non_Toy_Industrial_Defense_Whitepaper.pdf"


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
            self.drawString(54, 36, "OptiFlow ITS · Industrial-Grade Systems Specification & Non-Toy Defense Whitepaper")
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
        self.drawString(54, 752, "OPTIFLOW ITS · INDUSTRIAL-GRADE SYSTEMS SPECIFICATION & NON-TOY DEFENSE")
        self.drawRightString(612 - 54, 752, "CIVIL & SOFTWARE ENGINEERING DEFENSE")
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 746, 612 - 54, 746)

        # Running Bottom Footer
        self.setFont("Times-Roman", 8.5)
        self.drawString(54, 36, "OPTIFLOW ITS · UNIVERSITY AI PROJECT · RESULTS READ FROM RESULTS_SUMMARY.JSON")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(612 - 54, 36, page_str)
        self.setStrokeColor(colors.HexColor("#888888"))
        self.setLineWidth(0.5)
        self.line(54, 48, 612 - 54, 48)

        self.restoreState()


class NonToyDefenseDocGenerator:
    """Builder class for the industrial-grade non-toy whitepaper PDF."""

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
                name="AcademicDocTitle",
                fontName="Times-Bold",
                fontSize=16,
                leading=20,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#000000"),
                spaceAfter=6,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="AcademicDocSubtitle",
                fontName="Times-Italic",
                fontSize=11,
                leading=15,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#222222"),
                spaceAfter=12,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="AcademicMetaCenter",
                fontName="Times-Roman",
                fontSize=9.5,
                leading=13,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#333333"),
                spaceAfter=14,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="AcademicH1",
                fontName="Times-Bold",
                fontSize=14,
                leading=18,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
                spaceBefore=14,
                spaceAfter=6,
                keepWithNext=True,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="AcademicH2",
                fontName="Times-Bold",
                fontSize=13,
                leading=16.5,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#111111"),
                spaceBefore=10,
                spaceAfter=4,
                keepWithNext=True,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="AcademicH3",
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
                name="AcademicBody",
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
                name="AcademicBodyBold",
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
                name="AcademicBullet",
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
                name="FormulaBlock",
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
                name="CodeSnippet",
                fontName="Courier",
                fontSize=9.5,
                leading=12.5,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#111111"),
                spaceBefore=4,
                spaceAfter=6,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="TableCell",
                fontName="Times-Roman",
                fontSize=9.5,
                leading=12.5,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="TableCellBold",
                fontName="Times-Bold",
                fontSize=9.5,
                leading=12.5,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="TableCellHeader",
                fontName="Times-Bold",
                fontSize=9.5,
                leading=12.5,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#000000"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="VivaQ",
                fontName="Times-Bold",
                fontSize=12,
                leading=15.6,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#000000"),
                spaceBefore=10,
                spaceAfter=3,
                keepWithNext=True,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="VivaA",
                fontName="Times-Roman",
                fontSize=12,
                leading=15.6,
                alignment=TA_JUSTIFY,
                textColor=colors.HexColor("#111111"),
                spaceAfter=7,
            )
        )

    def build_whitepaper(self) -> None:
        """Construct the entire document structure."""
        self.f = _load_facts()
        self._add_title_and_metadata()
        self._add_chapter_1_executive_defense()
        self._add_chapter_2_ten_differentiators()
        self._add_chapter_3_subsystem_breakdown()
        self._add_chapter_4_mathematical_proofs()
        self._add_chapter_5_production_software_rigor()
        self._add_chapter_6_twenty_viva_defense_matrix()
        self._add_conclusion_and_signoff()

        # Build document
        self.doc.build(self.story, canvasmaker=NumberedCanvas)

    def _add_title_and_metadata(self) -> None:
        """Cover Title and Metadata Block."""
        self.story.append(
            Paragraph(
                "OPTIFLOW ITS: INDUSTRIAL-GRADE ARCHITECTURAL SPECIFICATION &amp; NON-TOY SYSTEMS DEFENSE",
                self.styles["AcademicDocTitle"],
            )
        )
        self.story.append(
            Paragraph(
                "A Technical Specification Separating a Safety-Aware Signal Control System from Naive Academic Prototypes: "
                "Inverse Perspective Mapping, NEMA Dual-Ring Interlocks, ITE Clearance, Multi-Regime Timing and Fail-Safe Fallback",
                self.styles["AcademicDocSubtitle"],
            )
        )
        self.story.append(
            HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#000000"), spaceBefore=4, spaceAfter=8)
        )
        meta_text = (
            "<b>Author:</b> OptiFlow University AI Project Team &nbsp;|&nbsp; "
            "<b>Document Type:</b> Architecture Specification &amp; Viva Defense<br/>"
            "<b>Engineering References (formulas implemented in code; no compliance testing performed):</b> NEMA TS 2 dual-ring concept, ITE clearance "
            "formulas, Webster (1958), HCM base saturation flow &nbsp;|&nbsp; "
            "<b>Validation:</b> Held-out image test split and SUMO microsimulation (paired seeds)"
        )
        self.story.append(Paragraph(meta_text, self.styles["AcademicMetaCenter"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#444444"), spaceBefore=2, spaceAfter=14)
        )

    def _add_chapter_1_executive_defense(self) -> None:
        """Chapter 1: The Executive Defense & The Litmus Test."""
        f = self.f
        self.story.append(Paragraph("Chapter 1: The Executive Defense &amp; The Industrial Litmus Test", self.styles["AcademicH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "A frequent and justifiable critique leveled against academic computer vision projects in the intelligent transportation "
            "domain is that they represent <b>'toy implementations'</b>: simplistic scripts that stitch an off-the-shelf "
            "object detector (e.g., standard YOLOv8) to a hardcoded conditional loop (e.g., <i>'if car_count &gt; 5 then green_time = 30'</i>). "
            "Such a script has no answer to the failure modes a real signal controller must handle: unbounded cycle lengths under heavy demand, "
            "unsafe phase changes without clearance intervals, and a frozen signal when the camera or the software stops working."
        )
        self.story.append(Paragraph(p1, self.styles["AcademicBody"]))

        p2 = (
            "<b>OptiFlow ITS</b> is built to address those failure modes in code. It implements formulas and controller structures taken "
            "from established traffic engineering practice: the <b>NEMA TS 2 dual-ring, eight-phase barrier structure</b>, the "
            "<b>Institute of Transportation Engineers (ITE)</b> yellow and all-red clearance formulas, <b>Webster's</b> optimum cycle and "
            "delay model, and literature Passenger Car Unit (PCU) factors. It has not been tested for compliance with any of these standards, "
            "and it has not been deployed at a real intersection. What it does provide is a detection-to-actuation pipeline with explicit "
            "safety logic, a software fail-safe, arterial coordination, and validation measured in SUMO microsimulation rather than asserted."
        )
        self.story.append(Paragraph(p2, self.styles["AcademicBody"]))

        self.story.append(Paragraph("1.1 The ITS Litmus Test: Six Criteria", self.styles["AcademicH2"]))
        p3 = (
            "We use six engineering criteria to separate a signal control system from a toy. Each criterion below is matched, in "
            "Chapter 2, to the code that addresses it:"
        )
        self.story.append(Paragraph(p3, self.styles["AcademicBody"]))

        c1 = (
            "<b>1. Spatial Metric Calibration (Not Screen Coordinates):</b> Speeds and distances measured in pixels are distorted by perspective: "
            "a far vehicle moves fewer pixels per metre than a near one. Measurements should be projected onto a ground plane in metres."
        )
        c2 = (
            "<b>2. Heterogeneous Fleet (Passenger Car Units):</b> Real traffic is mixed. A bus or truck does not discharge like a car, and a "
            "motorcycle does not either. Raw vehicle counting treats them identically; PCU weighting is the standard attempt to correct this, "
            "and it only helps if its factors match local discharge behaviour (Chapter 2, Pillar 3)."
        )
        c3 = (
            "<b>3. Dilemma Zone &amp; Clearance Protection:</b> A controller cannot switch a high-speed approach from green to red without "
            "a yellow change interval and an all-red clearance interval sized for approach speed and crossing width; otherwise drivers face "
            "an impossible stop-or-go decision."
        )
        c4 = (
            "<b>4. Behaviour Near and Above Capacity:</b> Webster's optimum cycle diverges as the critical flow ratio approaches 1.0 "
            "(<i>Y</i> &rarr; 1.0). A usable controller must bound the cycle and change strategy as demand approaches capacity."
        )
        c5 = (
            "<b>5. Dual-Ring Concurrency &amp; Barrier Interlocks:</b> Movements should be partitioned across concurrent rings separated by "
            "barriers, so non-conflicting movements can run together while conflicting movements can never be green at the same time."
        )
        c6 = (
            "<b>6. Fail-Safe Behaviour on Sensor Loss:</b> If the video feed stops or the lens is blocked, the adaptive controller has no valid "
            "input. The signal must not freeze; it must fall back to a safe pre-timed plan that still uses proper clearance intervals."
        )
        for c in (c1, c2, c3, c4, c5, c6):
            self.story.append(Paragraph(c, self.styles["AcademicBullet"]))

    def _add_chapter_2_ten_differentiators(self) -> None:
        """Chapter 2: The 10 Fundamental Engineering Differentiators."""
        f = self.f
        self.story.append(Paragraph("Chapter 2: The Ten Fundamental Engineering Differentiators", self.styles["AcademicH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        intro = (
            "The following section compares, pillar by pillar, a standard student or hobbyist prototype with OptiFlow ITS. Each "
            "subsection contrasts the naive methodology, its real-world failure mode, what OptiFlow implements, and where in the codebase "
            "it can be checked. Where a result is quoted it is read from <code>reports/results_summary.json</code> when this document is built."
        )
        self.story.append(Paragraph(intro, self.styles["AcademicBody"]))

        lit = f["pcu"]["literature_pcu"]
        eff = f["pcu"]["effective_pcu"]
        cor = f["cor"]
        clr = f["clr"]
        rob = f["robertson"]

        differentiators = [
            (
                "Pillar 1: Screen Pixel Heuristics vs. Ground-Plane Metric Mapping (4-Point IPM Homography)",
                "Naive Approach:",
                "Counting pixels, measuring 2D bounding box areas, or estimating speed from pixel displacement with one flat scale factor.",
                "Real-World Failure Mode:",
                "Perspective foreshortening. A vehicle far from the camera covers far fewer pixels per metre than one near the stop line, so a "
                "flat pixel-to-metre scale under-reads far vehicles and over-reads near ones, and pixel areas over-weight foreground vehicles.",
                "OptiFlow Engineering Solution:",
                "OptiFlow implements Inverse Perspective Mapping (IPM) from four image-to-ground point correspondences. The 3&times;3 homography "
                "<b>H</b> is computed with OpenCV's <code>cv2.getPerspectiveTransform</code>, which solves exactly for the eight unknowns of <b>H</b> "
                "from the four point pairs. Bounding-box ground-contact points are mapped to road coordinates (<i>X, Y</i>) in metres, and "
                "queue lengths and speeds are computed there. Studio 01 has a calibration panel (four surveyed road points, saved per source); "
                "without it a heuristic 7 m &times; 50 m plane scaled to the frame is used. Per-approach calibrations can also be stored through "
                "<code>MultiApproachIPM</code>.",
                "Verified Code Location:",
                "<code>src/analysis/ipm.py</code> &rarr; <code>IPMTransformer</code>, <code>pixel_to_ground()</code>; "
                "<code>src/analysis/ipm_calibration.py</code> &rarr; <code>MultiApproachIPM</code>",
            ),
            (
                "Pillar 2: Naive Per-Frame Detections vs. Tracking + Ground-Plane Kalman Filtering",
                "Naive Approach:",
                "Calling <code>yolo.predict()</code> on isolated frames and summing bounding boxes, with no identity persistence across time.",
                "Real-World Failure Mode:",
                "Intermittent occlusion and detector flicker. When a large vehicle passes in front of the camera, smaller vehicles disappear "
                "for several frames; a per-frame counter loses them and cannot measure their speed at all.",
                "OptiFlow Engineering Solution:",
                "OptiFlow uses ByteTrack through Ultralytics (<code>tracker=\"bytetrack.yaml\"</code>) to keep track identities across frames; "
                "ByteTrack has its own internal Kalman filter for bounding-box motion. Separately, OptiFlow runs its own "
                "<b>4-state constant-velocity Kalman filter</b> per track in ground coordinates, state <b>x</b> = [<i>X, Y, V<sub>x</sub>, "
                "V<sub>y</sub></i>] in metres and metres per second, with a white-noise-acceleration process model and a variable time step. "
                "Speed is read directly from the filtered velocity state. A unit test checks that a vehicle at constant speed reads the same speed "
                "near and far from the camera with homography + Kalman, which the old flat pixel scale did not.",
                "Verified Code Location:",
                "<code>src/analysis/kalman.py</code> &rarr; <code>ConstantVelocityKalman</code>; "
                "<code>src/analysis/kinematics.py</code> &rarr; <code>VehicleKinematics</code>; <code>src/models/detector.py</code> (ByteTrack)",
            ),
            (
                "Pillar 3: Raw Unit Vehicle Counts vs. Passenger Car Unit (PCU) Weighting, Tested in SUMO",
                "Naive Approach:",
                "Treating every detected object as a single, identical integer unit (Count = 1).",
                "Real-World Failure Mode:",
                "Buses and trucks start and discharge more slowly than cars, and motorcycles occupy less road space. Counting them identically "
                "can allocate green time that does not match the time each queue actually needs to clear.",
                "OptiFlow Engineering Solution:",
                f"OptiFlow converts class counts to PCU using literature factors stored in <code>src/config.py</code> "
                f"(motorcycle {lit['motorcycle']:.1f}, car {lit['car']:.1f}, autorickshaw {lit['autorickshaw']:.1f}, "
                f"bus {lit['bus']:.1f}, truck {lit['truck']:.1f}). These factors are marked NOT VERIFIED against the IRC:106 document text. "
                f"We therefore tested them: calibrating discharge headways in SUMO gives effective PCUs of about bus {eff['bus']:.2f}, "
                f"truck {eff['truck']:.2f}, motorcycle {eff['motorcycle']:.2f} and autorickshaw {eff['autorickshaw']:.2f}, with a saturation "
                f"flow of about {f['pcu']['saturation_flow_veh_h_lane']:.0f} veh/h/lane. On the same mixed traffic, the Webster plan built with "
                f"the literature factors gave {f['pcu']['literature_vs_naive_pct']:+.1f}% delay relative to naive counting, while the plan built "
                f"with calibrated factors gave {f['pcu']['calibrated_vs_naive_pct']:+.1f}%. PCU weighting is therefore only useful when its "
                f"factors are calibrated to local discharge behaviour.",
                "Verified Code Location:",
                "<code>src/config.py</code> &rarr; <code>PCU_FACTORS</code>, <code>pcu_for()</code>; "
                "<code>src/analysis/pcu.py</code> &rarr; <code>counts_to_pcu()</code>, <code>approach_pcu()</code>",
            ),
            (
                "Pillar 4: Polygon Box Counting vs. Velocity-Aware Queue Decomposition",
                "Naive Approach:",
                "Summing all detected vehicles whose bounding box centres lie inside a static region-of-interest (ROI) polygon.",
                "Real-World Failure Mode:",
                "False queue triggering. Vehicles moving freely through the ROI on green are counted as 'queued demand', so the green is "
                "extended for traffic that does not need it while the cross street waits.",
                "OptiFlow Engineering Solution:",
                f"OptiFlow classifies each tracked vehicle by its Kalman-filtered ground speed. A vehicle is <b>HALTED</b> (part of the standing "
                f"queue) when its speed stays below {f['halted_kmh']:.0f} km/h for at least {f['halt_hold_s']:.1f} s, <b>FLOWING</b> at or above "
                f"{f['flowing_kmh']:.0f} km/h, and <b>CREEPING</b> in between. Halted queue PCU and flowing throughput PCU are reported "
                f"separately per lane.",
                "Verified Code Location:",
                "<code>src/analysis/kinematics.py</code> &rarr; <code>VehicleKinematics.update()</code>, <code>KinematicLaneCounter</code>",
            ),
            (
                "Pillar 5: Arbitrary If-Else Timers vs. Webster Cycle Optimisation &amp; Webster Delay Model",
                "Naive Approach:",
                "Heuristic lookup rules: e.g., <i>'if cars &lt; 3 set 10s, else if cars &lt; 8 set 25s'</i>.",
                "Real-World Failure Mode:",
                "No relation to delay, no cycle equilibrium, and no way to compare plans quantitatively.",
                "OptiFlow Engineering Solution:",
                f"OptiFlow computes Webster's optimum cycle <i>C</i><sub>0</sub> = (1.5<i>L</i> + 5) / (1 - <i>Y</i>) and splits effective "
                f"green in proportion to critical flow ratios, <i>g<sub>i</sub></i> / <i>g<sub>j</sub></i> = <i>y<sub>i</sub></i> / "
                f"<i>y<sub>j</sub></i>, with lost time {f['lost_time']:.0f} s per phase, base saturation flow {f['sat_flow']:.0f} PCU/h/lane, "
                f"green clamped to [{f['min_green']:.0f}, {f['max_green']:.0f}] s and cycle to [{f['min_cycle']:.0f}, {f['max_cycle']:.0f}] s. "
                f"Plans are evaluated with Webster's (1958) delay model: a uniform delay term, an overflow (random) delay term, and an optional "
                f"empirical correction term.",
                "Verified Code Location:",
                "<code>src/decision/webster.py</code> &rarr; <code>webster_cycle()</code>, <code>webster_greens()</code>, <code>optimize()</code>; "
                "<code>src/decision/delay.py</code> &rarr; <code>webster_delay()</code>",
            ),
            (
                "Pillar 6: Unbounded Cycle Growth vs. Three-Regime Timing",
                "Naive Approach:",
                "Running delay optimisation or greedy demand loops unconstrained during peak hours.",
                "Real-World Failure Mode:",
                "As the critical flow ratio approaches 1.0, the Webster denominator (1 - <i>Y</i>) approaches zero and the computed cycle "
                "grows without bound; at or above 1.0 it becomes negative and meaningless. Very long greens also let queues spill back "
                "into upstream junctions.",
                "OptiFlow Engineering Solution:",
                f"OptiFlow selects one of three regimes from <i>Y</i>. Regime 1 (<i>Y</i> &lt; {f['regime1']:.2f}): standard Webster cycle and "
                f"splits. Regime 2 ({f['regime1']:.2f} &le; <i>Y</i> &lt; {f['regime2']:.2f}): a stretched, bounded cycle with greens in strict "
                f"proportion to flow ratios to equalise degree of saturation. Regime 3 (<i>Y</i> &ge; {f['regime2']:.2f}): the cycle is locked "
                f"to <i>C</i><sub>max</sub> = {f['max_cycle']:.0f} s, non-bottleneck phases receive metered green, and the remaining green "
                f"goes to the bottleneck approach to flush its standing queue.",
                "Verified Code Location:",
                "<code>src/decision/dual_regime.py</code> &rarr; <code>DualRegimeOptimizer</code>, <code>OptimizationRegime</code>",
            ),
            (
                "Pillar 7: Instantaneous Signal Snapping vs. ITE Clearance &amp; Dilemma-Zone Extension",
                "Naive Approach:",
                "Switching green directly to red, or using a fixed, uncalibrated short yellow.",
                "Real-World Failure Mode:",
                "Type II dilemma zones: a driver too close to stop comfortably and too far to clear the junction before red, a recognised "
                "contributor to rear-end and right-angle crashes.",
                "OptiFlow Engineering Solution:",
                f"Clearance intervals come from the ITE formulas: yellow <i>y</i> = <i>t<sub>r</sub></i> + <i>v</i> / (2<i>a</i> + 2<i>gG</i>) "
                f"and all-red <i>r</i> = (<i>W</i> + <i>L</i>) / <i>v</i>. With the design values in code this gives {clr['yellow_s']:.2f} s "
                f"yellow at {f['design_speed']:.0f} km/h and {clr['all_red_s']:.2f} s all-red for a {f['crossing_m']:.0f} m crossing; protected "
                f"left turns use {clr['left_yellow_s']:.1f} s / {clr['left_all_red_s']:.2f} s. These intervals are used by the NEMA dual ring, "
                f"the actuator, the fail-safe, preemption and the live policy. The actuated controller also extends green for a fast vehicle "
                f"approaching the stop line, but its rule order is min-green, rest-in-green, max-out, dilemma-zone extension, gap-out, so the "
                f"extension can never push green beyond max green.",
                "Verified Code Location:",
                "<code>src/decision/clearance.py</code> &rarr; <code>ite_yellow_s()</code>, <code>ite_all_red_s()</code>; "
                "<code>src/decision/actuator.py</code> &rarr; <code>AdaptiveActuator.step()</code>",
            ),
            (
                "Pillar 8: Simple Sequential 4-Phase Loops vs. NEMA Dual-Ring 8-Phase Concurrency",
                "Naive Approach:",
                "Cycling through a hardcoded, rigid four-stage sequential state machine (Phase A &rarr; Phase B &rarr; Phase C &rarr; Phase D).",
                "Real-World Failure Mode:",
                "A sequential controller cannot run a protected left turn together with a compatible through movement, and cannot let one "
                "ring move on when its movement has cleared early, so green time is wasted.",
                "OptiFlow Engineering Solution:",
                "OptiFlow implements the NEMA TS 2 style dual-ring, eight-phase structure. Ring 1 (Phases 1-4) and Ring 2 (Phases 5-8) run "
                "concurrently; two barriers separate the major-street and minor-street stages, and neither ring may cross a barrier until both "
                "rings have finished their yellow and red clearance. Compatible pairs (e.g., Phase 2 + Phase 6, or lead-lag left/through pairs) "
                "are listed explicitly and every other pair is rejected. Each phase has its own min/max green, gap-out extension and "
                "ITE-derived clearance, and preemption uses each phase's configured yellow and all-red.",
                "Verified Code Location:",
                "<code>src/decision/nema_dual_ring.py</code> &rarr; <code>NEMADualRingController</code>, <code>are_phases_compatible()</code>",
            ),
            (
                "Pillar 9: Software Crash Vulnerability vs. Fail-Safe Watchdog with Pre-Timed Fallback",
                "Naive Approach:",
                "Driving the signal directly from the perception loop, with no supervision of the camera feed.",
                "Real-World Failure Mode:",
                "If the camera feed drops or the lens is covered, the adaptive logic acts on stale or empty data, for example holding a "
                "green indefinitely or starving an approach that is in fact queued.",
                "OptiFlow Engineering Solution:",
                f"OptiFlow runs a software watchdog modelled on NEMA fail-safe practice. Every frame is a heartbeat; if no frame arrives for more "
                f"than {f['fs_timeout']:.1f} s, or the frame's pixel variance falls below a threshold (black screen or covered lens), the "
                f"watchdog enters FAILSAFE_ACTIVE and drives a pre-timed fixed-cycle plan ({f['fs_green']:.0f} s green per phase) with the same "
                f"ITE yellow and all-red intervals. It returns to adaptive control only after the feed has been healthy for "
                f"{f['fs_recovery']:.1f} s. This is a software watchdog; it is not a hardware conflict monitor or malfunction management unit.",
                "Verified Code Location:",
                "<code>src/decision/fail_safe.py</code> &rarr; <code>NEMAFailSafeWatchdog</code>, <code>HealthState</code>, <code>FailureReason</code>",
            ),
            (
                "Pillar 10: Isolated Single-Camera Demos vs. Arterial Green-Wave Coordination",
                "Naive Approach:",
                "Operating each junction in complete isolation from its neighbours.",
                "Real-World Failure Mode:",
                "Platoons released by one junction arrive at the next one on red, producing repeated stops along the arterial.",
                "OptiFlow Engineering Solution:",
                f"OptiFlow coordinates junctions on a common cycle with green-wave offsets &theta; = (<i>d</i>/<i>v</i>) mod <i>C</i>, and "
                f"computes Robertson platoon dispersion and progression bandwidth. In a SUMO three-junction arterial (common cycle "
                f"{cor['cycle_s']:.0f} s, offsets J1 {cor['offsets_s']['J1']:.0f} s, J2 {cor['offsets_s']['J2']:.0f} s, J3 "
                f"{cor['offsets_s']['J3']:.0f} s) at design demand (v/c {cor['design_v_over_c']:.2f}), the progressed direction measured "
                f"{-cor['travel_time_reduction_pct']:+.1f}% travel time and {-cor['stops_reduction_pct']:+.1f}% stops relative to simultaneous "
                f"offsets over {cor['n_seeds']} paired seeds. The opposite direction measured "
                f"{-cor['opposite_direction_travel_time_reduction_pct']:+.1f}% travel time against simultaneous offsets but more stops than "
                f"random offsets, which is the expected one-way progression trade-off.",
                "Verified Code Location:",
                "<code>src/decision/corridor_coordinator.py</code> &rarr; <code>RobertsonPlatoonParams</code>, <code>CorridorCoordinator</code>, "
                "<code>progression_bandwidth_s()</code>",
            ),
        ]

        for title, h_naive, p_naive, h_fail, p_fail, h_sol, p_sol, h_code, p_code in differentiators:
            flowables = [
                Paragraph(title, self.styles["AcademicH2"]),
                Paragraph(f"<b>{h_naive}</b> {p_naive}", self.styles["AcademicBody"]),
                Paragraph(f"<b>{h_fail}</b> {p_fail}", self.styles["AcademicBody"]),
                Paragraph(f"<b>{h_sol}</b> {p_sol}", self.styles["AcademicBody"]),
                Paragraph(f"<b>{h_code}</b> {p_code}", self.styles["AcademicBody"]),
                Spacer(1, 4),
            ]
            self.story.append(KeepTogether(flowables))

        # Comparative Master Table
        self.story.append(Spacer(1, 6))
        self.story.append(Paragraph("2.1 Master Architecture Comparison Matrix", self.styles["AcademicH2"]))
        rows = [
            ("Coordinate Metrology", "Uncalibrated 2D pixel bounding boxes; perspective distortion ignored.",
             "4-point IPM homography (<code>cv2.getPerspectiveTransform</code>) to a metric ground plane.",
             "<code>src/analysis/ipm.py</code><br/>Projective geometry"),
            ("Tracking &amp; Speed", "Frame-by-frame raw detections; no identity, no speed.",
             "ByteTrack identities + 4-state constant-velocity Kalman filter in metres.",
             "<code>src/analysis/kalman.py</code><br/><code>src/analysis/kinematics.py</code>"),
            ("Traffic Fleet", "Raw unit vehicle count: Bus = Car = Motorcycle = 1 unit.",
             "PCU conversion; literature factors tested against SUMO-calibrated factors.",
             "<code>src/config.py</code><br/><code>src/analysis/pcu.py</code>"),
            ("Queue Quantification", "Box centre in polygon; counts moving traffic as queued.",
             f"Speed-based HALTED / CREEPING / FLOWING states (halted &lt; {f['halted_kmh']:.0f} km/h).",
             "<code>src/analysis/kinematics.py</code>"),
            ("Discharge Calibration", "Assumes a fixed textbook saturation flow or none.",
             "Headway-based saturation flow calibrator (EMA of observed departure headways).",
             "<code>src/analysis/saturation.py</code>"),
            ("Signal Optimisation", "Ad-hoc if-else statements (e.g. <i>if &gt; 5 set 30s</i>).",
             "Webster optimum cycle and splits + Webster (1958) delay model.",
             "<code>src/decision/webster.py</code><br/><code>src/decision/delay.py</code>"),
            ("Oversaturation Control", "Unconstrained cycle growth.",
             "Three regimes by <i>Y</i>: Webster, near-capacity equalisation, bottleneck gating at <i>C</i><sub>max</sub>.",
             "<code>src/decision/dual_regime.py</code>"),
            ("Intersection Safety", "Instantaneous phase toggles; no clearance calculation.",
             "ITE yellow and all-red intervals; bounded dilemma-zone extension.",
             "<code>src/decision/clearance.py</code><br/><code>src/decision/actuator.py</code>"),
            ("Phase Interlocking", "Rigid 4-stage sequential loop.",
             "NEMA dual-ring 8-phase concurrency with barrier synchronisation.",
             "<code>src/decision/nema_dual_ring.py</code>"),
            ("Fail-Safe Protection", "No watchdog; stale data drives the signal.",
             f"Feed-timeout ({f['fs_timeout']:.1f} s) and occlusion watchdog with pre-timed fallback.",
             "<code>src/decision/fail_safe.py</code>"),
            ("Network Scalability", "Isolated single junction; no coordination.",
             "Common cycle, green-wave offsets, Robertson dispersion; measured in SUMO.",
             "<code>src/decision/corridor_coordinator.py</code>"),
        ]
        table_data = [
            [
                Paragraph("Architectural Dimension", self.styles["TableCellHeader"]),
                Paragraph("Naive Academic 'Toy' Prototype", self.styles["TableCellHeader"]),
                Paragraph("OptiFlow ITS Engine", self.styles["TableCellHeader"]),
                Paragraph("Code Reference", self.styles["TableCellHeader"]),
            ]
        ]
        for dim, naive, opti, ref in rows:
            table_data.append(
                [
                    Paragraph(f"<b>{dim}</b>", self.styles["TableCellBold"]),
                    Paragraph(naive, self.styles["TableCell"]),
                    Paragraph(opti, self.styles["TableCell"]),
                    Paragraph(ref, self.styles["TableCell"]),
                ]
            )

        t = Table(table_data, colWidths=[90, 135, 165, 114])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAEAEA")),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        self.story.append(t)
        self.story.append(Spacer(1, 10))

    def _add_chapter_3_subsystem_breakdown(self) -> None:
        """Chapter 3: Subsystem Breakdown Across All Studios."""
        f = self.f
        det = f["det"]
        cnt = f["cnt"]
        cor = f["cor"]
        self.story.append(Paragraph("Chapter 3: Full Subsystem Breakdown Across Operational Studios", self.styles["AcademicH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        intro = (
            "To show that OptiFlow ITS is one engineered system rather than a collection of disjointed scripts, this chapter maps "
            "each of the seven Streamlit studios to the modules it exercises and the logic it runs."
        )
        self.story.append(Paragraph(intro, self.styles["AcademicBody"]))

        rl_lines = "<br/>".join(f["rl_sentences"])
        studios = [
            (
                "3.1 Studio 01: Intersection Video Analysis",
                "app/studios/1_Intersection_Analysis.py, src/inference/analyze_video.py, src/analysis/ipm.py, src/analysis/kinematics.py",
                "Studio 01 runs the fine-tuned YOLOv8n detector with ByteTrack on an uploaded video, assigns tracks to lane ROIs, projects "
                "ground-contact points through the IPM homography (a surveyed 4-point calibration from the studio's panel, or a heuristic default "
                "scaled to the frame), and estimates speed with the ground-plane Kalman filter. Vehicles are split into halted queue and flowing throughput, "
                "and class counts are converted to PCU.",
            ),
            (
                "3.2 Studio 02: Signal Plan",
                "app/studios/2_Signal_Plan.py, src/decision/webster.py, src/decision/dual_regime.py, src/decision/delay.py",
                "Studio 02 turns approach PCU flows into flow ratios <i>y<sub>i</sub></i> = <i>q<sub>i</sub></i> / <i>S</i>, selects the "
                "timing regime from <i>Y</i>, computes the cycle and green splits, and compares the plan with a fixed plan using Webster's "
                "delay model (uniform + overflow delay).",
            ),
            (
                "3.3 Studio 03: Model and Metrics",
                "app/studios/3_Model_and_Metrics.py, reports/results_summary.json",
                f"Studio 03 reports measured perception accuracy. On a held-out test split of {cnt['images']} images "
                f"({cnt['gt_boxes']:,} boxes), the fine-tuned YOLOv8n reaches mAP@0.5 {det['finetuned_map50_7cls']:.3f} and mAP@0.5:0.95 "
                f"{det['finetuned_map50_95_7cls']:.3f} over 7 classes. On the {len(det['fair_classes'])} classes shared with COCO "
                f"({', '.join(det['fair_classes'])}), mAP@0.5 rises from {det['coco_map50_4cls']:.3f} (COCO YOLOv8n) to "
                f"{det['finetuned_map50_4cls']:.3f} ({det['delta_map50_4cls']:+.3f}). Per-image counting: MAE {cnt['mae']:.3f} vehicles, "
                f"RMSE {cnt['rmse']:.3f}, R&sup2; {cnt['r2']:.3f}, Pearson r {cnt['pearson_r']:.3f}, exact-count match "
                f"{cnt['exact_match_pct']:.1f}%.",
            ),
            (
                "3.4 Studio 04: Reinforcement Learning Signal Control (SUMO Digital Twin)",
                "app/studios/4_RL_Signal_Control.py, src/rl/live_policy.py, src/sumo/co_simulation.py, src/rl/train.py, src/rl/evaluate.py",
                "Studio 04 lets the user run PPO, Rule-Based (actuated) and Fixed-Time controllers against a SUMO digital twin. "
                f"PPO (Stable-Baselines3, <code>MlpPolicy</code>, trained in <code>src/rl/train.py</code>) observes normalised queue and phase "
                f"features and chooses each step between keeping and switching phase (min green and yellow enforced). The offline evaluation "
                f"(<code>src/rl/evaluate.py</code>) measures delay as {f['rl_metric']}. Current paired-seed results, read from the results file:<br/>{rl_lines}",
            ),
            (
                "3.5 Studio 05: NEMA 8-Phase Dual-Ring Studio",
                "app/studios/5_NEMA_8Phase_Studio.py, src/decision/nema_dual_ring.py, src/sumo/nema_network.py",
                "Studio 05 runs the NEMA dual-ring, eight-phase controller with two barriers and an explicit compatibility table, so that "
                "conflicting movements cannot be authorised together. A preemption call is served through the same controller using each "
                "phase's configured yellow and all-red clearance.",
            ),
            (
                "3.6 Studio 06: Live CCTV Studio",
                "app/studios/6_Live_CCTV_Studio.py, src/inference/rtsp_stream.py, src/decision/fail_safe.py",
                "Studio 06 reads a live or simulated stream through a threaded frame reader and feeds each frame to the fail-safe watchdog. "
                f"A feed gap above {f['fs_timeout']:.1f} s or a near-blank frame switches the signal to the pre-timed fallback plan with ITE "
                "clearance intervals, and adaptive control resumes after a healthy recovery window.",
            ),
            (
                "3.7 Studio 07: Corridor Coordination",
                "app/studios/7_Corridor_Coordination.py, src/decision/corridor_coordinator.py, src/sumo/corridor_network.py",
                f"Studio 07 coordinates a three-junction arterial on a common {cor['cycle_s']:.0f} s cycle with green-wave offsets. "
                f"The measured SUMO results for this corridor are: progressed-direction travel time {-cor['travel_time_reduction_pct']:+.1f}% and stops "
                f"{-cor['stops_reduction_pct']:+.1f}% versus simultaneous offsets at v/c {cor['design_v_over_c']:.2f}, and travel time "
                f"{-cor['oversaturated_travel_time_reduction_pct']:+.1f}% under oversaturated demand (v/c {cor['oversaturated_v_over_c']:.2f}), "
                f"{cor['n_seeds']} paired seeds.",
            ),
        ]

        for title, path, desc in studios:
            flowables = [
                Paragraph(title, self.styles["AcademicH2"]),
                Paragraph(f"<b>Primary Source Path:</b> <code>{path}</code>", self.styles["AcademicBody"]),
                Paragraph(desc, self.styles["AcademicBody"]),
                Spacer(1, 4),
            ]
            self.story.append(KeepTogether(flowables))

    def _add_chapter_4_mathematical_proofs(self) -> None:
        """Chapter 4: Mathematical Derivations & Safety Proofs."""
        f = self.f
        clr = f["clr"]
        rob = f["robertson"]
        self.story.append(Paragraph("Chapter 4: Mathematical Formulations &amp; Safety Derivations", self.styles["AcademicH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        intro = (
            "This chapter presents the mathematics behind OptiFlow's main modules, stated in the form the code implements, "
            "drawing on projective geometry, state estimation, traffic flow theory and policy optimisation."
        )
        self.story.append(Paragraph(intro, self.styles["AcademicBody"]))

        # Formulation 1
        p1_title = "4.1 Formulation 1: Four-Point Planar Homography and Kalman Speed Estimation"
        p1_text = (
            "<b>Objective:</b> Map image coordinates [<i>u, v, 1</i>]<sup><i>T</i></sup> to road-plane coordinates "
            "[<i>X, Y, 1</i>]<sup><i>T</i></sup> in metres, then estimate speed in metres per second.<br/>"
            "<b>Homography:</b> For points on a plane, the mapping is projective:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>s</i> [<i>X, Y, 1</i>]<sup><i>T</i></sup> = <b>H</b> [<i>u, v, 1</i>]<sup><i>T</i></sup><br/>"
            "where <b>H</b> is 3&times;3 with 8 degrees of freedom (fixing <i>h</i><sub>33</sub> = 1). Each correspondence <i>i</i> gives two "
            "linear equations:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>X<sub>i</sub></i> (<i>h</i><sub>31</sub> <i>u<sub>i</sub></i> + <i>h</i><sub>32</sub> <i>v<sub>i</sub></i> + 1) = "
            "<i>h</i><sub>11</sub> <i>u<sub>i</sub></i> + <i>h</i><sub>12</sub> <i>v<sub>i</sub></i> + <i>h</i><sub>13</sub><br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>Y<sub>i</sub></i> (<i>h</i><sub>31</sub> <i>u<sub>i</sub></i> + <i>h</i><sub>32</sub> <i>v<sub>i</sub></i> + 1) = "
            "<i>h</i><sub>21</sub> <i>u<sub>i</sub></i> + <i>h</i><sub>22</sub> <i>v<sub>i</sub></i> + <i>h</i><sub>23</sub><br/>"
            "Four correspondences give exactly eight equations in eight unknowns, a square linear system that "
            "<code>cv2.getPerspectiveTransform</code> solves directly (no over-determined fit is needed or performed). The inverse "
            "<b>H</b><sup>-1</sup> maps ground points back to the image for overlays.<br/>"
            "<b>Kalman filter:</b> In ground coordinates each track has state <b>x</b> = [<i>X, Y, V<sub>x</sub>, V<sub>y</sub></i>]<sup><i>T</i></sup> "
            "with constant-velocity transition <b>F</b>(&Delta;<i>t</i>) and measurement <b>z</b> = [<i>X, Y</i>]. Process noise follows the "
            "discrete white-noise-acceleration model, per axis <b>Q</b> = &sigma;<sub>a</sub><sup>2</sup> [[&Delta;<i>t</i><sup>4</sup>/4, "
            "&Delta;<i>t</i><sup>3</sup>/2], [&Delta;<i>t</i><sup>3</sup>/2, &Delta;<i>t</i><sup>2</sup>]], so irregular frame intervals are handled "
            "through &Delta;<i>t</i>. Speed is |(<i>V<sub>x</sub>, V<sub>y</sub></i>)| from the filtered state, weighted by the Kalman gain rather "
            "than a fixed smoothing constant."
        )
        self.story.append(Paragraph(p1_title, self.styles["AcademicH2"]))
        self.story.append(Paragraph(p1_text, self.styles["AcademicBody"]))

        # Formulation 2
        p2_title = "4.2 Formulation 2: Webster's Optimum Cycle &amp; Oversaturation Divergence"
        p2_text = (
            "<b>Objective:</b> State Webster's delay-minimising cycle length and show why an unbounded implementation fails "
            "under oversaturated conditions.<br/>"
            "<b>Formulation:</b> Webster's (1958) average delay per vehicle on an approach with green ratio &lambda; = <i>g/C</i> is:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>d</i> = <i>C</i> (1 - &lambda;)<sup>2</sup> / (2 (1 - &lambda; <i>x</i>)) + "
            "<i>x</i><sup>2</sup> / (2 <i>q</i> (1 - <i>x</i>)) [ - 0.65 (<i>C</i>/<i>q</i><sup>2</sup>)<sup>1/3</sup> <i>x</i><sup>(2 + 5&lambda;)</sup> ]<br/>"
            "where <i>x</i> = <i>q</i> / (&lambda; <i>S</i>) is the degree of saturation; the bracketed correction term is optional in the code. "
            "Minimising total delay with respect to cycle length gives Webster's approximation:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>C</i><sub>0</sub> = (1.5 <i>L</i> + 5) / (1 - <i>Y</i>)<br/>"
            "where <i>L</i> is total lost time per cycle and <i>Y</i> = &sum; <i>y<sub>i</sub></i> is the sum of critical flow ratios.<br/>"
            "<b>Divergence:</b><br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;lim<sub><i>Y &rarr; 1.0</i><sup>-</sup></sub> (1.5 <i>L</i> + 5) / (1 - <i>Y</i>) = +&infin;<br/>"
            "As demand approaches capacity, the formula asks for an unbounded cycle, and for <i>Y</i> &ge; 1 it has no meaningful value. "
            f"This is why OptiFlow clamps the cycle to [{f['min_cycle']:.0f}, {f['max_cycle']:.0f}] s and switches regime at "
            f"<i>Y</i> = {f['regime1']:.2f} and <i>Y</i> = {f['regime2']:.2f} (Chapter 2, Pillar 6)."
        )
        self.story.append(Paragraph(p2_title, self.styles["AcademicH2"]))
        self.story.append(Paragraph(p2_text, self.styles["AcademicBody"]))

        # Formulation 3
        p3_title = "4.3 Formulation 3: ITE Clearance Intervals and the Type II Dilemma Zone"
        p3_text = (
            "<b>Objective:</b> Show the conditions behind Type II dilemma zones and how the ITE clearance intervals are sized against them.<br/>"
            "<b>Formulation:</b> A vehicle approaches at speed <i>v</i> on grade <i>G</i>, with perception-reaction time <i>t<sub>r</sub></i> "
            "and comfortable deceleration <i>a</i>. Its stopping distance is:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>X<sub>s</sub></i> = <i>v t<sub>r</sub></i> + <i>v</i><sup>2</sup> / (2<i>a</i> + 2<i>gG</i>)<br/>"
            "A driver who keeps going at <i>v</i> through a yellow of length <i>y</i> can be up to <i>X<sub>c</sub></i> = <i>v y</i> from the stop "
            "line at yellow onset and still reach it before red. If <i>X<sub>s</sub></i> &gt; <i>X<sub>c</sub></i>, drivers between the two "
            "distances can neither stop comfortably nor reach the stop line in time: a Type II dilemma zone. Setting <i>X<sub>c</sub></i> = "
            "<i>X<sub>s</sub></i> gives the ITE yellow change interval, and an all-red interval then covers the time to cross the conflict area:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>y</i> = <i>t<sub>r</sub></i> + <i>v</i> / (2<i>a</i> + 2<i>gG</i>) &nbsp;&nbsp;&nbsp;&nbsp;and&nbsp;&nbsp;&nbsp;&nbsp; "
            "<i>r</i> = (<i>W</i> + <i>L</i>) / <i>v</i><br/>"
            f"With the code's design values (<i>t<sub>r</sub></i> = {f['reaction_s']:.1f} s, <i>a</i> = {f['decel']:.2f} m/s<sup>2</sup>, "
            f"<i>G</i> = 0, <i>L</i> = {f['veh_len']:.1f} m) this gives <i>y</i> = {clr['yellow_s']:.2f} s at {f['design_speed']:.0f} km/h and "
            f"<i>r</i> = {clr['all_red_s']:.2f} s for <i>W</i> = {f['crossing_m']:.0f} m. Yellow is bounded below at {f['min_yellow']:.0f} s. "
            "Under these model assumptions the interval removes the dilemma zone for a driver at the design speed; it cannot cover drivers "
            "who exceed that speed, which is why the actuator also extends green for fast approaching vehicles, within max green."
        )
        self.story.append(Paragraph(p3_title, self.styles["AcademicH2"]))
        self.story.append(Paragraph(p3_text, self.styles["AcademicBody"]))

        # Formulation 4
        p4_title = "4.4 Formulation 4: Robertson's Platoon Dispersion and Green-Wave Offsets"
        p4_text = (
            "<b>Objective:</b> Model how a platoon spreads between two coordinated junctions, and set offsets so platoons meet green.<br/>"
            "<b>Formulation:</b> Robertson's recursive model gives the downstream arrival flow in 1 s steps:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>q</i><sup>down</sup>(<i>t</i>) = <i>F</i> &middot; <i>q</i><sup>up</sup>(<i>t</i> - <i>T</i>&prime;) + "
            "(1 - <i>F</i>) &middot; <i>q</i><sup>down</sup>(<i>t</i> - 1)<br/>"
            "with <i>T</i>&prime; = &beta; <i>T</i> and the smoothing factor:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>F</i> = 1 / (1 + &alpha; &beta; <i>T</i>)<br/>"
            f"where <i>T</i> is the link travel time. The code uses the commonly cited defaults &alpha; = {rob.alpha:.2f} and "
            f"&beta; = {rob.beta:.2f}. Offsets are set as &theta;<sub><i>j</i></sub> = (<i>d<sub>j</sub></i> / <i>v</i>) mod <i>C</i>, and the "
            "coordinator reports progression bandwidth and the predicted share of arrivals on green. The measured effect of these offsets "
            "is given in Chapter 2, Pillar 10."
        )
        self.story.append(Paragraph(p4_title, self.styles["AcademicH2"]))
        self.story.append(Paragraph(p4_text, self.styles["AcademicBody"]))

        # Formulation 5
        p5_title = "4.5 Formulation 5: PPO Clipped Surrogate Objective"
        p5_text = (
            "<b>Objective:</b> Explain how PPO limits the size of each policy update during training.<br/>"
            "<b>Formulation:</b> With probability ratio <i>r<sub>t</sub></i>(&theta;) = "
            "&pi;<sub>&theta;</sub>(<i>a<sub>t</sub></i> | <i>s<sub>t</sub></i>) / &pi;<sub>&theta;<sub>old</sub></sub>(<i>a<sub>t</sub></i> | <i>s<sub>t</sub></i>), "
            "PPO maximises the clipped surrogate:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<i>L</i><sup>CLIP</sup>(&theta;) = &Ecirc;<sub><i>t</i></sub> [ min( <i>r<sub>t</sub></i>(&theta;) &Acirc;<sub><i>t</i></sub>, "
            "clip(<i>r<sub>t</sub></i>(&theta;), 1 - &epsilon;, 1 + &epsilon;) &Acirc;<sub><i>t</i></sub> ) ]<br/>"
            f"where &epsilon; = {f['clip']:.2f} in <code>src/rl/train.py</code> and &Acirc;<sub><i>t</i></sub> is the Generalized Advantage "
            f"Estimate (&lambda; = {f['gae']:.2f}). Taking the minimum gives a pessimistic objective, and ratios outside [1 - &epsilon;, 1 + &epsilon;] "
            "contribute no further gradient, which keeps individual updates small. This stabilises training; it does not guarantee that the "
            "learned policy outperforms a baseline, which can only be established by evaluation (Chapter 3, Studio 04)."
        )
        self.story.append(Paragraph(p5_title, self.styles["AcademicH2"]))
        self.story.append(Paragraph(p5_text, self.styles["AcademicBody"]))

    def _add_chapter_5_production_software_rigor(self) -> None:
        """Chapter 5: Software Robustness & Real-World Edge Cases."""
        f = self.f
        self.story.append(Paragraph("Chapter 5: Software Robustness, Edge Cases &amp; Known Limitations", self.styles["AcademicH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        intro = (
            "A signal control system has to keep working when inputs misbehave. This chapter lists the edge cases OptiFlow handles in code "
            "and, just as importantly, the ones it does not yet handle."
        )
        self.story.append(Paragraph(intro, self.styles["AcademicBody"]))

        edge_cases = [
            (
                "5.1 Edge Case 1: Camera Feed Loss &amp; Lens Occlusion",
                "<b>Hazard:</b> A dropped stream, a covered lens or a black frame leaves the adaptive controller with no valid input.<br/>"
                f"<b>OptiFlow Safeguard:</b> The fail-safe watchdog treats each frame as a heartbeat. A gap longer than {f['fs_timeout']:.1f} s or "
                "a frame with near-zero pixel variance moves the controller to a pre-timed fixed-cycle plan that keeps the ITE yellow and all-red "
                f"intervals. Adaptive control resumes after {f['fs_recovery']:.1f} s of healthy frames.",
            ),
            (
                "5.2 Edge Case 2: Detector Noise &amp; Track Jitter",
                "<b>Hazard:</b> Bounding boxes jitter from frame to frame, so raw position differences give noisy speeds and spurious "
                "halted/flowing transitions.<br/>"
                "<b>OptiFlow Safeguard:</b> Speeds come from the ground-plane Kalman filter, which weights each measurement against its model "
                "prediction. Motion states use a speed band (halted below "
                f"{f['halted_kmh']:.0f} km/h, flowing at or above {f['flowing_kmh']:.0f} km/h) plus a {f['halt_hold_s']:.1f} s hold before a "
                "vehicle is declared halted, which prevents rapid state flipping.",
            ),
            (
                "5.3 Edge Case 3: Emergency Vehicle Preemption",
                "<b>Hazard:</b> Emergency vehicles need priority without bypassing safety interlocks.<br/>"
                "<b>OptiFlow Safeguard:</b> The preemption module recognises emergency classes from detector labels and requests a priority phase "
                "through the NEMA controller. The transition uses each phase's configured yellow and all-red, and yellow is never shortened below "
                f"{f['min_yellow']:.0f} s. <b>Limitation:</b> the fine-tuned detector's seven classes do not include emergency vehicles, so in the "
                "current build preemption must be triggered by a labelled input or manually.",
            ),
            (
                "5.4 Edge Case 4: Unreliable Network Streams",
                "<b>Hazard:</b> RTSP streams stall or reconnect, and blocking capture calls can freeze the control loop.<br/>"
                "<b>OptiFlow Safeguard:</b> Frames are read on a background thread (<code>ThreadedFrameReader</code>) that exposes the latest frame "
                "and stream health telemetry, so the control loop never blocks on capture. If frames stop arriving, the watchdog of Edge Case 1 takes over.",
            ),
            (
                "5.5 Known Limitations",
                "OptiFlow does <b>not</b> currently implement: pedestrian phases or pedestrian clearance timing; compensation for camera "
                "vibration or homography drift (the IPM is static); weather-specific detection handling; or an interactive IPM calibration "
                "interface in Studio 01. Literature PCU factors are not verified against the IRC:106 text, and end-to-end latency on embedded "
                "hardware has not been measured. The system has been validated on a held-out image test split and in SUMO microsimulation only; "
                "it has not been deployed or validated at a real intersection.",
            ),
        ]

        for title, desc in edge_cases:
            flowables = [
                Paragraph(title, self.styles["AcademicH2"]),
                Paragraph(desc, self.styles["AcademicBody"]),
                Spacer(1, 4),
            ]
            self.story.append(KeepTogether(flowables))

        # Testing & Software Quality
        self.story.append(Spacer(1, 6))
        self.story.append(Paragraph("5.6 Software Engineering Quality Assurance &amp; Verification", self.styles["AcademicH2"]))
        p_test = (
            "OptiFlow has an automated <code>pytest</code> suite under <code>tests/</code>. It covers, among others: IPM homography mapping, "
            "the ground-plane Kalman filter (including the near/far constant-speed check), kinematic queue states, ITE clearance values, "
            "Webster cycle and delay calculations, the three-regime optimiser, actuator rule order (max-out before dilemma-zone extension), "
            "NEMA dual-ring barrier exclusion, the fail-safe watchdog, emergency preemption, corridor coordination, and the SUMO environment "
            "and controllers. Results quoted in the documents are not typed in by hand: they are read from "
            "<code>reports/results_summary.json</code>, which is built from the experiment outputs."
        )
        self.story.append(Paragraph(p_test, self.styles["AcademicBody"]))

    def _add_chapter_6_twenty_viva_defense_matrix(self) -> None:
        """Chapter 6: 20-Question Examiner & Senior Defense Matrix."""
        f = self.f
        det = f["det"]
        cnt = f["cnt"]
        cor = f["cor"]
        pcu = f["pcu"]
        eff = pcu["effective_pcu"]
        clr = f["clr"]
        self.story.append(Paragraph("Chapter 6: The 20-Question Examiner &amp; Senior Defense Matrix", self.styles["AcademicH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        intro = (
            "This chapter gives prepared answers to twenty challenging questions an examiner or senior engineer could ask about OptiFlow. "
            "Each answer points to the code that implements the claim, and to a measured result where one exists."
        )
        self.story.append(Paragraph(intro, self.styles["AcademicBody"]))

        rl_lines = " ".join(f["rl_sentences"])
        viva_qas = [
            (
                "Q1: 'Isn't this project just a simple script that counts cars with YOLO and changes the light if one side has more cars?'",
                "A: No. Detection is only the perception layer. On top of it OptiFlow implements: (1) a 4-point IPM homography to measure in "
                "metres, (2) ByteTrack identities plus a 4-state ground-plane Kalman filter for speed, (3) PCU conversion, tested against "
                "SUMO-calibrated factors, (4) Webster timing with a three-regime guard near capacity, and (5) NEMA dual-ring barrier interlocks "
                "with ITE clearance intervals and a fail-safe watchdog. Each layer is in its own module and is exercised by the test suite.",
            ),
            (
                "Q2: 'Why did you use ByteTrack instead of DeepSORT or simple SORT?'",
                "A: SORT only associates high-confidence detections, so tracks fragment when a vehicle is partly occluded and its score drops. "
                "DeepSORT adds a re-identification CNN, which costs an extra network pass per frame. ByteTrack keeps the motion-only design but "
                "adds a second association stage for low-score detections, recovering many occluded vehicles without a re-ID network. It is "
                "available directly in Ultralytics, which kept the pipeline simple.",
            ),
            (
                "Q3: 'How do you measure vehicle speeds in km/h from a single angled camera without LiDAR or radar?'",
                "A: The ground-contact point of each box is mapped to road coordinates in metres with a 4-point homography from "
                "<code>cv2.getPerspectiveTransform</code> (<code>src/analysis/ipm.py</code>). A 4-state constant-velocity Kalman filter "
                "(<code>src/analysis/kalman.py</code>) then estimates position and velocity in metres per second, with the real frame interval "
                "as &Delta;<i>t</i>. A unit test confirms that a vehicle at constant speed reads the same speed near and far from the camera. "
                "Absolute accuracy depends on the four calibration points; without a surveyed calibration Studio 01's km/h values "
                "are approximate. We have not measured speed accuracy against radar.",
            ),
            (
                "Q4: 'Why can't you just count the number of bounding boxes inside a lane polygon to determine queue length?'",
                "A: A polygon cannot tell a stopped vehicle from one passing through on green. Counting moving vehicles as queue inflates demand "
                "and extends green for traffic that does not need it. In <code>src/analysis/kinematics.py</code> a vehicle only joins the queue "
                f"when its filtered speed stays below {f['halted_kmh']:.0f} km/h for at least {f['halt_hold_s']:.1f} s.",
            ),
            (
                "Q5: 'Why do you need Passenger Car Units (PCU)? Why not just count every vehicle as 1 unit?'",
                "A: Because different vehicle types use different amounts of green time. But our own experiment shows the factors matter: "
                f"with the literature factors from <code>src/config.py</code>, the Webster plan in SUMO gave "
                f"{pcu['literature_vs_naive_pct']:+.1f}% delay compared with naive counting, while factors calibrated from SUMO discharge "
                f"headways (bus about {eff['bus']:.2f}, truck about {eff['truck']:.2f}, motorcycle about {eff['motorcycle']:.2f}) gave "
                f"{pcu['calibrated_vs_naive_pct']:+.1f}%. So PCU weighting is not automatically better; it has to be calibrated to local discharge.",
            ),
            (
                "Q6: 'Why does Webster's equation fail during peak traffic hours, and how does your system handle it?'",
                "A: <i>C</i><sub>0</sub> = (1.5<i>L</i> + 5) / (1 - <i>Y</i>) diverges as <i>Y</i> &rarr; 1.0 and is meaningless at or above 1. "
                f"OptiFlow (<code>src/decision/dual_regime.py</code>) uses Webster only for <i>Y</i> &lt; {f['regime1']:.2f}; between "
                f"{f['regime1']:.2f} and {f['regime2']:.2f} it uses a stretched, bounded cycle with greens proportional to flow ratios; at "
                f"<i>Y</i> &ge; {f['regime2']:.2f} it locks the cycle to {f['max_cycle']:.0f} s, meters non-bottleneck phases, and gives the "
                "remaining green to the bottleneck approach.",
            ),
            (
                "Q7: 'What is a Type II Dilemma Zone, and why does your project need to solve it?'",
                "A: It is the stretch of approach where a driver at the design speed can neither stop comfortably nor reach the stop line before "
                "red. In <code>src/decision/clearance.py</code> OptiFlow sizes the yellow with the ITE formula <i>y</i> = <i>t<sub>r</sub></i> + "
                f"<i>v</i> / (2<i>a</i> + 2<i>gG</i>), {clr['yellow_s']:.2f} s at {f['design_speed']:.0f} km/h, and the all-red with "
                f"<i>r</i> = (<i>W</i> + <i>L</i>) / <i>v</i>, {clr['all_red_s']:.2f} s for a {f['crossing_m']:.0f} m crossing. The actuator also "
                "extends green for a fast approaching vehicle, but only after the max-out check.",
            ),
            (
                "Q8: 'Why did you implement NEMA dual-ring concurrency instead of a standard 4-stage sequential state machine?'",
                "A: A sequential controller forces compatible movements into separate stages, for example it cannot run a protected left turn "
                "with the compatible through movement, and it cannot let one ring advance when its movement clears early. The dual ring "
                "(<code>src/decision/nema_dual_ring.py</code>) runs Ring 1 (Phases 1-4) and Ring 2 (Phases 5-8) concurrently, lists the "
                "compatible pairs explicitly, and holds both rings at each barrier until both have finished clearance, so conflicting movements "
                "are never green together. We have not quantified its capacity gain over a sequential controller.",
            ),
            (
                "Q9: 'What happens if your camera feed stops or your perception pipeline freezes?'",
                "A: The fail-safe watchdog (<code>src/decision/fail_safe.py</code>) receives a heartbeat with every frame. If no frame arrives "
                f"for more than {f['fs_timeout']:.1f} s, or the frame is nearly blank (covered lens), it switches to a pre-timed fixed-cycle plan "
                "with ITE yellow and all-red intervals instead of leaving the last state in place. It returns to adaptive control after "
                f"{f['fs_recovery']:.1f} s of healthy frames. This is a software safeguard; a field installation would still need a hardware "
                "conflict monitor, which this project does not provide.",
            ),
            (
                "Q10: 'Why did you use Proximal Policy Optimization (PPO), and does it beat your baselines?'",
                "A: PPO is a stable, widely used on-policy actor-critic method for discrete actions; its clipped objective "
                f"(&epsilon; = {f['clip']:.2f}) keeps each update small, which makes training less sensitive to hyperparameters than DQN-style "
                "value learning. Whether it beats the baselines is an empirical question. With delay measured as "
                f"{f['rl_metric']}, the current paired-seed results are: {rl_lines}",
            ),
            (
                "Q11: 'How do you coordinate traffic lights across a multi-intersection corridor rather than just a single junction?'",
                "A: <code>src/decision/corridor_coordinator.py</code> puts the junctions on a common cycle, sets green-wave offsets "
                "&theta; = (<i>d</i>/<i>v</i>) mod <i>C</i>, and computes Robertson platoon dispersion and progression bandwidth. In SUMO "
                f"(three junctions, {cor['cycle_s']:.0f} s cycle, offsets {cor['offsets_s']['J1']:.0f} / {cor['offsets_s']['J2']:.0f} / "
                f"{cor['offsets_s']['J3']:.0f} s, {cor['n_seeds']} paired seeds) the progressed direction measured "
                f"{-cor['travel_time_reduction_pct']:+.1f}% travel time and {-cor['stops_reduction_pct']:+.1f}% stops versus simultaneous "
                f"offsets at v/c {cor['design_v_over_c']:.2f}, and {-cor['oversaturated_travel_time_reduction_pct']:+.1f}% travel time at "
                f"v/c {cor['oversaturated_v_over_c']:.2f}. The opposite direction gains less "
                f"({-cor['opposite_direction_travel_time_reduction_pct']:+.1f}% travel time) and has more stops than random offsets, a "
                "known trade-off of one-way progression.",
            ),
            (
                "Q12: 'How does your system prevent signal chattering or rapid toggling between phases?'",
                f"A: Three mechanisms: (1) a minimum green of {f['min_green']:.0f} s before any termination, (2) gap-out only after a sustained "
                "gap in arrivals, and (3) a hold time before a vehicle is classified as halted, so queue estimates do not flicker. Every phase "
                "change also pays the full yellow and all-red, so the controller has no incentive to toggle.",
            ),
            (
                "Q13: 'What is saturation flow rate (S), and why not just use the standard 1900 value from textbooks?'",
                f"A: The {f['sat_flow']:.0f} PCU/h/lane base value assumes ideal conditions. OptiFlow uses it as the default, and "
                "<code>src/analysis/saturation.py</code> can recalibrate it from observed discharge headways (4th queued vehicle onward, "
                "smoothed with an exponential moving average). In our SUMO calibration the measured saturation flow was about "
                f"{pcu['saturation_flow_veh_h_lane']:.0f} veh/h/lane, which shows why a calibrated value is preferable to an assumed one.",
            ),
            (
                "Q14: 'How do you handle severe visual occlusion when a bus or truck stops in front of the camera?'",
                "A: ByteTrack's second association stage keeps low-score detections attached to existing tracks, and its internal Kalman motion "
                "model carries a lost track for a short buffer so the identity can be recovered when the vehicle reappears. Our ground-plane "
                "Kalman filter keeps the vehicle's last estimated speed. A long, complete occlusion can still break a track; we do not claim "
                "otherwise.",
            ),
            (
                "Q15: 'How does your system measure intersection performance?'",
                "A: For signal plans, OptiFlow computes average delay per vehicle with Webster's (1958) model "
                "(<code>src/decision/delay.py</code>). For controllers, it measures delay directly in SUMO as "
                f"{f['rl_metric']}, over paired seeds with 95% confidence intervals. It does not currently assign HCM Level of Service grades.",
            ),
            (
                "Q16: 'Why didn't you just use inductive loops or other point sensors instead of computer vision?'",
                "A: A loop detects presence at one point. It cannot measure queue extent, classify vehicles for PCU, or track speeds along "
                "the approach, and installing it requires cutting the pavement. A calibrated camera can do all of these from one non-intrusive "
                "sensor, at the cost of sensitivity to occlusion and lighting, which is why the fail-safe watchdog exists.",
            ),
            (
                "Q17: 'How do you prevent greedy actuation from starving low-demand minor approaches?'",
                f"A: Every green is bounded by a maximum ({f['max_green']:.0f} s in the actuator, per-phase limits in the NEMA controller), "
                "and the max-out rule is checked before the dilemma-zone extension, so continuous arrivals on the main street cannot hold green "
                "indefinitely. The dual-ring barriers also force service to the other street in every cycle.",
            ),
            (
                "Q18: 'What is the end-to-end processing latency of OptiFlow?'",
                "A: We have not benchmarked end-to-end latency on embedded hardware, so we do not quote a figure. Architecturally, capture runs "
                "on its own thread so slow inference cannot block the controller, and the signal logic runs once per second of signal time, "
                "which is far less demanding than per-frame perception.",
            ),
            (
                "Q19: 'How did you validate your system without deploying it on a live intersection?'",
                "A: Perception was validated on a held-out test split of "
                f"{cnt['images']} images (mAP@0.5 {det['finetuned_map50_7cls']:.3f}, counting R&sup2; {cnt['r2']:.3f}). Control was validated "
                "in Eclipse SUMO via TraCI with paired seeds and 95% confidence intervals: the PCU experiment, the corridor green wave "
                f"({-cor['travel_time_reduction_pct']:+.1f}% travel time at design demand) and the controller comparison of Q10. "
                "These are simulation results, not field results.",
            ),
            (
                "Q20: 'In one sentence, why is OptiFlow an ITS and not a toy?'",
                "A: Because it does not map box counts to timers; it measures traffic in metres with an IPM homography and Kalman filtering, "
                "times signals with Webster's method guarded for near-capacity demand, enforces ITE clearance and NEMA dual-ring interlocks, "
                "falls back safely when its camera fails, and reports every performance claim from measured experiments.",
            ),
        ]

        for q, a in viva_qas:
            flowables = [
                Paragraph(q, self.styles["VivaQ"]),
                Paragraph(f"<b>Defense:</b> {a}", self.styles["VivaA"]),
                Spacer(1, 4),
            ]
            self.story.append(KeepTogether(flowables))

    def _add_conclusion_and_signoff(self) -> None:
        """Chapter 7: Conclusion & Project Status."""
        self.story.append(Paragraph("Chapter 7: Conclusion &amp; Project Status", self.styles["AcademicH1"]))
        self.story.append(
            HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#000000"), spaceBefore=2, spaceAfter=8)
        )

        p1 = (
            "This whitepaper sets out the theoretical, mathematical and practical specification of the OptiFlow Intelligent "
            "Transportation System. By combining ground-plane metric mapping, Kalman state estimation, Webster timing with a near-capacity "
            "guard, ITE clearance intervals, NEMA dual-ring interlocks, a fail-safe watchdog and arterial coordination, OptiFlow goes well "
            "beyond a detection demo. Its performance claims are limited to what was measured: a held-out image test split and paired-seed "
            "SUMO experiments. Field deployment would additionally require site calibration, hardware conflict monitoring and approval by "
            "the responsible traffic authority."
        )
        self.story.append(Paragraph(p1, self.styles["AcademicBody"]))
        self.story.append(Spacer(1, 8))

        signoff_data = [
            [
                Paragraph("<b>Project Status:</b> University AI project; simulation-validated, not field-deployed", self.styles["TableCell"]),
                Paragraph("<b>Verification:</b> Automated pytest suite; results read from results_summary.json", self.styles["TableCell"]),
            ],
            [
                Paragraph("<b>Engineering References:</b> NEMA TS 2 dual ring, ITE clearance, Webster (1958); formulas only", self.styles["TableCell"]),
                Paragraph("<b>Simulation Engine:</b> Eclipse SUMO via TraCI", self.styles["TableCell"]),
            ],
            [
                Paragraph("<b>Primary Source Repository:</b> OptiFlow ITS Core Architecture", self.styles["TableCell"]),
                Paragraph("<b>Perception:</b> Fine-tuned YOLOv8n + ByteTrack (Ultralytics)", self.styles["TableCell"]),
            ],
        ]
        t = Table(signoff_data, colWidths=[252, 252])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F6F6F6")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#888888")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#000000")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        self.story.append(t)


def _load_facts() -> dict:
    """Collect every number quoted in the document at build time.

    Results come from verified_results (reports/results_summary.json); design
    constants come from the modules that use them. Nothing is typed in by hand.
    """
    from xml.sax.saxutils import escape

    from src.analysis import kinematics as kin
    from src.decision import clearance as clr_mod
    from src.decision.corridor_coordinator import RobertsonPlatoonParams
    from src.decision.dual_regime import DualRegimeOptimizer
    from src.decision.fail_safe import NEMAFailSafeWatchdog

    rl = vr.rl_paired()
    rl_sentences = [escape(vr.rl_sentence(ctrl, scen)) for scen in rl for ctrl in rl[scen]]
    regimes = DualRegimeOptimizer()
    watchdog = NEMAFailSafeWatchdog()
    return {
        "det": vr.detection(),
        "cnt": vr.counting(),
        "pcu": vr.pcu_headline(),
        "cor": vr.corridor_headline(),
        "clr": vr.clearance(),
        "rl_sentences": rl_sentences,
        "rl_metric": escape(vr.rl_metric()),
        "robertson": RobertsonPlatoonParams(),
        "regime1": regimes.regime1_threshold,
        "regime2": regimes.regime2_threshold,
        "fs_timeout": watchdog.timeout_s,
        "fs_recovery": watchdog.recovery_window_s,
        "fs_green": watchdog.fallback_green_s,
        "halted_kmh": kin.HALTED_KMH,
        "flowing_kmh": kin.FLOWING_KMH,
        "halt_hold_s": kin.HALT_HOLD_S,
        "reaction_s": clr_mod.REACTION_TIME_S,
        "decel": clr_mod.COMFORT_DECEL_MPS2,
        "veh_len": clr_mod.DESIGN_VEHICLE_LENGTH_M,
        "design_speed": clr_mod.DESIGN_THROUGH_SPEED_KMH,
        "crossing_m": clr_mod.THROUGH_CROSSING_M,
        "min_yellow": clr_mod.MIN_YELLOW_S,
        "sat_flow": config.SATURATION_FLOW,
        "lost_time": config.LOST_TIME_PER_PHASE,
        "min_green": config.MIN_GREEN,
        "max_green": config.MAX_GREEN,
        "min_cycle": config.MIN_CYCLE,
        "max_cycle": config.MAX_CYCLE,
        "clip": PPO_CLIP_RANGE,
        "gae": PPO_GAE_LAMBDA,
    }


# PPO hyperparameters as set in src/rl/train.py (PPO(..., clip_range=0.2, gae_lambda=0.95)).
PPO_CLIP_RANGE = 0.2
PPO_GAE_LAMBDA = 0.95


def main() -> None:
    """Generate the PDF whitepaper."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    generator = NonToyDefenseDocGenerator(OUTPUT_PDF_PATH)
    generator.build_whitepaper()
    print(f"Successfully generated: {OUTPUT_PDF_PATH}")


if __name__ == "__main__":
    main()
