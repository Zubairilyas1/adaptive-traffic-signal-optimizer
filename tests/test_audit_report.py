"""Unit tests for Municipal Traffic Engineering Audit Report Generator."""

from __future__ import annotations

from pathlib import Path
import pytest

from src.reports.audit_report import (
    MunicipalAuditData,
    generate_municipal_pdf_report,
)


def test_generate_default_municipal_pdf():
    pdf_bytes = generate_municipal_pdf_report()

    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 15_000  # Should be substantial multi-page vector PDF
    assert pdf_bytes[:4] == b"%PDF"


def test_generate_custom_municipal_pdf(tmp_path: Path):
    custom_data = MunicipalAuditData(
        intersection_name="Downtown Corridor & 5th Ave",
        jurisdiction="City Transportation Bureau",
        controller_mode="Dual-Regime Adaptive Optimizer",
        cycle_length_s=90.0,
        fixed_delay_s=55.0,
        ppo_delay_s=22.0,
        metric_queues_m={"North": 45.0, "South": 40.0, "East": 15.0, "West": 10.0},
    )

    out_file = tmp_path / "test_audit.pdf"
    res_bytes = generate_municipal_pdf_report(custom_data, out_path=out_file)

    assert out_file.exists()
    assert out_file.stat().st_size == len(res_bytes)
    assert out_file.stat().st_size > 15_000


def test_audit_defaults_contain_no_invented_measurements():
    """Regression: the report used to ship sample delays (16.2 s 'PPO'), sample
    queues and three fake red-light violations whenever a caller omitted them."""
    d = MunicipalAuditData()
    assert d.approach_volumes == {} and d.metric_queues_m == {}
    assert d.violations_summary == [] and d.total_violations_recorded == 0
    for field_name in ("fixed_delay_s", "webster_delay_s", "actuated_delay_s", "ppo_delay_s",
                       "cycle_length_s", "critical_flow_ratio_y"):
        assert getattr(d, field_name) is None, field_name


def test_audit_pdf_renders_with_partial_data():
    pdf = generate_municipal_pdf_report(
        MunicipalAuditData(fixed_delay_s=40.0, webster_delay_s=30.0, delay_source="Webster 1958 delay model")
    )
    assert pdf[:4] == b"%PDF"


def test_audit_pdf_tolerates_partial_violation_records():
    """L2: a violation dict missing fields raised KeyError and killed the whole PDF."""
    pdf = generate_municipal_pdf_report(
        MunicipalAuditData(violations_summary=[{"track_id": 7}, {"class": "car", "speed_km_h": None}])
    )
    assert pdf[:4] == b"%PDF"
