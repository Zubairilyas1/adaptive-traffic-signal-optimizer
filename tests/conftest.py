"""Shared test setup."""

from __future__ import annotations

import pytest

from src import config


@pytest.fixture(autouse=True)
def _isolated_telemetry_db(tmp_path, monkeypatch):
    """Never let a test write into the real data/traffic_telemetry.db (tracker M4)."""
    monkeypatch.setattr(config, "TELEMETRY_DB", tmp_path / "telemetry_test.db")
