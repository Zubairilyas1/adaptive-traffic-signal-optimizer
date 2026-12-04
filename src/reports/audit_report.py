"""Official Municipal Traffic Engineering Audit Report Generator.

Compiles complete, publication-ready multi-page vector PDF engineering reports
integrating PCU demand analysis, 3D IPM physical queues, PPO micro-simulation benchmarks,
law enforcement violations, and municipal certification.
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from src.decision.clearance import DEFAULT_ALL_RED_S, DEFAULT_YELLOW_S
import numpy as np

from src import config

logger = logging.getLogger(__name__)


@dataclass
class MunicipalAuditData:
    """Consolidated dataset for generating an official municipal traffic audit report."""

    intersection_name: str = "Central Junction (Node C)"
    jurisdiction: str = "Municipal Department of Transportation"
    controller_mode: str = "PPO Neural Agent (Closed-Loop Digital Twin)"
    date_str: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    # Every measurement defaults to "not supplied". The PDF prints exactly what
    # the caller measured and marks the rest as not recorded - it never fills
    # gaps with sample numbers.
    approach_volumes: dict[str, dict[str, Any]] = field(default_factory=dict)
    metric_queues_m: dict[str, float] = field(default_factory=dict)
    cycle_length_s: Optional[float] = None
    phase_greens_s: dict[str, float] = field(default_factory=dict)
    regime_name: Optional[str] = None
    critical_flow_ratio_y: Optional[float] = None
    fixed_delay_s: Optional[float] = None
    webster_delay_s: Optional[float] = None    # analytical Webster plan (Studio 02)
    actuated_delay_s: Optional[float] = None   # SUMO rule-based (Studio 04)
    ppo_delay_s: Optional[float] = None        # SUMO PPO agent (Studio 04)
    delay_source: str = ""                     # e.g. "Webster 1958 delay model" / "SUMO, 10 paired seeds"
    total_violations_recorded: int = 0
    preemption_activations: int = 0
    violations_summary: list[dict[str, Any]] = field(default_factory=list)


def generate_municipal_pdf_report(
    data: Optional[MunicipalAuditData] = None,
    out_path: Optional[Path | str] = None,
) -> bytes:
    """Generate a multi-page A4 vector PDF municipal audit report.

    Parameters:
        data: MunicipalAuditData instance containing metrics and benchmarks.
        out_path: Optional path to write the PDF to disk.

    Returns:
        bytes: Raw PDF binary buffer.
    """
    if data is None:
        data = MunicipalAuditData()

    buf = io.BytesIO()

    with PdfPages(buf) as pdf:
        # =====================================================================
        # PAGE 1: EXECUTIVE AUDIT & TRAFFIC DEMAND INVENTORY
        # =====================================================================
        fig1 = plt.figure(figsize=(8.27, 11.69), dpi=150)  # Standard A4 Portrait
        fig1.patch.set_facecolor("#ffffff")

        # Top Header Banner
        header_ax = fig1.add_axes([0.08, 0.88, 0.84, 0.08])
        header_ax.axis("off")
        header_ax.text(
            0.0, 0.75,
            f"{data.jurisdiction.upper()} — TRAFFIC OPERATIONS DIVISION",
            fontsize=12, fontweight="bold", color="#1e293b", family="sans-serif",
        )
        header_ax.text(
            0.0, 0.40,
            "OFFICIAL INTELLIGENT TRANSPORTATION SYSTEM (ITS) AUDIT REPORT",
            fontsize=15, fontweight="heavy", color="#0f766e", family="sans-serif",
        )
        header_ax.text(
            0.0, 0.05,
            f"Intersection: {data.intersection_name}  |  Audit Timestamp: {data.date_str}  |  Controller: {data.controller_mode}",
            fontsize=8.5, color="#64748b", family="sans-serif",
        )

        # Dividing Rule
        fig1.add_artist(plt.Line2D([0.08, 0.92], [0.865, 0.865], color="#0f766e", linewidth=2.0))

        # Section 1: Geometric & PCU Volume Breakdown Table
        sec1_ax = fig1.add_axes([0.08, 0.62, 0.84, 0.22])
        sec1_ax.axis("off")
        sec1_ax.text(0.0, 1.0, "1. APPROACH INVENTORY & PCU DEMAND (PCU factors: src/config.py)", fontsize=11, fontweight="bold", color="#0f172a")

        headers = ["Approach", "Cars", "Motorcycles", "Buses", "Trucks", "Total PCU", "Queue (m)"]
        table_rows = []
        app_volumes = data.approach_volumes or {}
        metric_queues = data.metric_queues_m or {}
        for app, counts in app_volumes.items():
            counts_dict = counts if isinstance(counts, dict) else {}
            q_m = metric_queues.get(app)
            table_rows.append([
                str(app),
                str(counts_dict.get("car", 0)),
                str(counts_dict.get("motorcycle", 0)),
                str(counts_dict.get("bus", 0)),
                str(counts_dict.get("truck", 0)),
                f"{counts_dict.get('total_pcu', 0.0):.1f}",
                "not measured" if q_m is None else f"{q_m:.1f} m",
            ])
        if not table_rows:
            table_rows = [["No approach counts supplied", "-", "-", "-", "-", "-", "-"]]

        table = sec1_ax.table(
            cellText=table_rows,
            colLabels=headers,
            loc="center",
            cellLoc="center",
            colColours=["#e2e8f0"] * len(headers),
        )
        table.auto_set_font_size(False)
        table.set_fontsize(8.5)
        table.scale(1.0, 1.5)

        # Section 2: Visual Charts (PCU Distribution & Physical Queue in Meters)
        ax_pie = fig1.add_axes([0.08, 0.32, 0.38, 0.25])
        approaches = list(app_volumes.keys())
        pcu_shares = [app_volumes[a].get("total_pcu", 0.0) if isinstance(app_volumes[a], dict) else 0.0 for a in approaches]
        if sum(pcu_shares) > 0:
            colors_pie = ["#0ea5e9", "#06b6d4", "#10b981", "#f59e0b", "#a78bfa", "#f472b6"]
            ax_pie.pie(pcu_shares, labels=approaches, autopct="%1.1f%%",
                       colors=(colors_pie * 2)[:len(approaches)], startangle=140, textprops={"fontsize": 8})
        else:
            ax_pie.axis("off")
            ax_pie.text(0.5, 0.5, "No PCU counts supplied", ha="center", va="center", fontsize=9, color="#64748b")
        ax_pie.set_title("Approach PCU Demand Share", fontsize=9.5, fontweight="bold", color="#1e293b")

        ax_bar = fig1.add_axes([0.54, 0.32, 0.38, 0.25])
        q_names = list(metric_queues.keys())
        queues_m = [metric_queues[a] for a in q_names]
        bars = ax_bar.bar(q_names, queues_m, color="#3b82f6", width=0.55)
        if not q_names:
            ax_bar.text(0.5, 0.5, "No queue measurements supplied", ha="center", va="center",
                        transform=ax_bar.transAxes, fontsize=9, color="#64748b")
        ax_bar.set_ylabel("Physical Queue Length (meters)", fontsize=8)
        ax_bar.set_title("IPM Homography Queue Length (m)", fontsize=9.5, fontweight="bold", color="#1e293b")
        ax_bar.tick_params(axis="both", which="major", labelsize=8)
        ax_bar.grid(axis="y", linestyle="--", alpha=0.5)
        for bar in bars:
            yval = bar.get_height()
            ax_bar.text(bar.get_x() + bar.get_width() / 2.0, yval + 1.0, f"{yval:.1f}m", ha="center", va="bottom", fontsize=8)

        # Footer Page 1
        foot1_ax = fig1.add_axes([0.08, 0.04, 0.84, 0.20])
        foot1_ax.axis("off")
        foot1_text = (
            "METHODOLOGY NOTES & CALIBRATION STANDARDS:\n"
            "• Detection: fine-tuned YOLOv8n; tracking: ByteTrack.\n"
            "• Speed: IPM homography to ground plane + constant-velocity Kalman filter.\n"
            "• Queue: vehicles below 5 km/h (held 0.5 s); length measured on the ground plane.\n"
            "• PCU factors from src/config.py (not verified against a published standard).\n"
        )
        foot1_ax.text(0.0, 0.8, foot1_text, fontsize=8, color="#475569", family="monospace", linespacing=1.6)
        foot1_ax.text(0.95, 0.0, "Page 1 of 2", fontsize=8, color="#94a3b8")

        pdf.savefig(fig1)
        plt.close(fig1)

        # =====================================================================
        # PAGE 2: CONTROLLER BENCHMARKS, LAW ENFORCEMENT & CERTIFICATION
        # =====================================================================
        fig2 = plt.figure(figsize=(8.27, 11.69), dpi=150)
        fig2.patch.set_facecolor("#ffffff")

        # Header Page 2
        h2_ax = fig2.add_axes([0.08, 0.90, 0.84, 0.06])
        h2_ax.axis("off")
        h2_ax.text(0.0, 0.5, "2. SIGNAL TIMING OPTIMIZATION & EMPIRICAL PERFORMANCE", fontsize=12, fontweight="bold", color="#0f766e")
        fig2.add_artist(plt.Line2D([0.08, 0.92], [0.89, 0.89], color="#0f766e", linewidth=1.5))

        # Signal Plan Overview
        plan_ax = fig2.add_axes([0.08, 0.77, 0.84, 0.10])
        plan_ax.axis("off")
        cyc = "not supplied" if data.cycle_length_s is None else f"{data.cycle_length_s:.1f} s"
        y_val = "not supplied" if data.critical_flow_ratio_y is None else f"{data.critical_flow_ratio_y:.3f}"
        plan_summary = (
            f"• Cycle Length: {cyc}   |   Critical Flow Ratio (Y): {y_val}\n"
            f"• Optimization Regime: {data.regime_name or 'not supplied'}\n"
            f"• Green Allocations: " + (", ".join([f"{k}: {v:.1f}s" for k, v in data.phase_greens_s.items()]) if data.phase_greens_s else "not supplied") + "\n"
            f"• Safety Clearances (ITE kinematic, 50 km/h): Yellow = {DEFAULT_YELLOW_S:.2f} s   |   All-Red = {DEFAULT_ALL_RED_S:.2f} s"
        )
        plan_ax.text(0.0, 0.8, plan_summary, fontsize=8.5, color="#1e293b", family="sans-serif", linespacing=1.6)

        # Delay comparison: only the controllers the caller actually evaluated
        delay_ax = fig2.add_axes([0.08, 0.54, 0.84, 0.19])
        entries = [
            ("Fixed-Time Baseline", data.fixed_delay_s, "#94a3b8"),
            ("Webster Optimized Plan", data.webster_delay_s, "#0ea5e9"),
            ("Rule-Based Actuated", data.actuated_delay_s, "#38bdf8"),
            ("PPO Agent", data.ppo_delay_s, "#059669"),
        ]
        entries = [e for e in entries if e[1] is not None]
        title = "Average Delay per Vehicle" + (f" ({data.delay_source})" if data.delay_source else "")
        delay_ax.set_title(title, fontsize=9.5, fontweight="bold", color="#1e293b")
        if entries:
            hbars = delay_ax.barh([e[0] for e in entries], [e[1] for e in entries],
                                  color=[e[2] for e in entries], height=0.45)
            delay_ax.set_xlabel("Average Delay (seconds / vehicle)", fontsize=8)
            delay_ax.tick_params(axis="both", which="major", labelsize=8)
            delay_ax.grid(axis="x", linestyle="--", alpha=0.5)
            for hbar in hbars:
                xval = hbar.get_width()
                delay_ax.text(xval + 1.0, hbar.get_y() + hbar.get_height() / 2.0, f"{xval:.1f} s/veh",
                              ha="left", va="center", fontsize=8)
            if data.fixed_delay_s and len(entries) > 1:
                notes = []
                for name, val, _ in entries[1:]:
                    change = (data.fixed_delay_s - val) / data.fixed_delay_s * 100.0
                    notes.append(f"{name}: {abs(change):.1f}% {'less' if change >= 0 else 'more'} delay vs fixed")
                delay_ax.text(0.98, 0.95, "\n".join(notes), transform=delay_ax.transAxes, ha="right", va="top",
                              fontsize=7.5, color="#0f172a",
                              bbox=dict(boxstyle="round,pad=0.3", facecolor="#f8fafc", edgecolor="#94a3b8", alpha=0.9))
        else:
            delay_ax.axis("off")
            delay_ax.text(0.5, 0.5, "No delay benchmarks supplied", ha="center", va="center", fontsize=9, color="#64748b")

        # Section 3: Law Enforcement & Safety Audit Table
        enf_ax = fig2.add_axes([0.08, 0.32, 0.84, 0.18])
        enf_ax.axis("off")
        enf_ax.text(0.0, 1.0, "3. LAW ENFORCEMENT & EMERGENCY PREEMPTION AUDIT LOG", fontsize=11, fontweight="bold", color="#0f172a")

        v_headers = ["Infraction ID", "Class", "Recorded Speed", "Approach", "Time", "Status"]
        v_rows = []
        for v in (data.violations_summary or []):
            # tolerate partial records: show "n/a" rather than crash the whole PDF
            speed = v.get("speed_km_h")
            v_rows.append([
                f"VIOL-{v.get('track_id', '?')}",
                str(v.get("class", v.get("vehicle_class", "n/a"))).title(),
                f"{float(speed):.1f} km/h" if isinstance(speed, (int, float)) else "n/a",
                str(v.get("approach", "n/a")),
                str(v.get("time", v.get("timestamp", "n/a"))),
                "RED-LIGHT INFRACTION",
            ])
        if not v_rows:
            v_rows = [["-", "-", "-", "-", "-", "No violations recorded in this session"]]

        v_table = enf_ax.table(
            cellText=v_rows,
            colLabels=v_headers,
            loc="center",
            cellLoc="center",
            colColours=["#fee2e2"] * len(v_headers),
        )
        v_table.auto_set_font_size(False)
        v_table.set_fontsize(8)
        v_table.scale(1.0, 1.4)

        # Section 4: Data provenance (this is a student project, not an engineering certification)
        cert_ax = fig2.add_axes([0.08, 0.06, 0.84, 0.20])
        cert_ax.axis("off")
        cert_ax.text(0.0, 0.95, "4. DATA PROVENANCE", fontsize=11, fontweight="bold", color="#0f172a")
        cert_box_text = (
            "Generated automatically by OptiFlow (academic project). Values shown are exactly those supplied\n"
            "by the calling studio; anything not measured is marked 'not supplied'. Clearance intervals use the\n"
            "ITE kinematic formulas. This report is not a professional engineering certification."
        )
        cert_ax.text(0.0, 0.70, cert_box_text, fontsize=8, color="#334155", linespacing=1.5)

        cert_ax.text(0.95, 0.0, "Page 2 of 2", fontsize=8, color="#94a3b8")

        pdf.savefig(fig2)
        plt.close(fig2)

    pdf_bytes = buf.getvalue()
    if out_path:
        out_p = Path(out_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(pdf_bytes)
        logger.info(f"Exported municipal audit PDF to {out_p}")

    return pdf_bytes
