"""Delay table renders without Arrow type errors (tracker F15)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from app.utils import delay_csv, delay_records  # noqa: E402
from src import config  # noqa: E402
from src.decision.delay import compare  # noqa: E402
from src.decision.intersection import load_intersection  # noqa: E402
from src.decision.webster import optimize  # noqa: E402


def test_delay_table_converts_to_arrow():
    inter = load_intersection(config.ROOT / "configs" / "intersections" / "default.json")
    flows = {p.id: 600.0 for p in inter.phases}
    ratios = {p.id: flows[p.id] / inter.approach_for_phase(p.id).saturation_flow for p in inter.phases}
    comp = compare(inter, flows, optimize(inter, ratios))
    df = pd.DataFrame(delay_records(comp))
    pa.Table.from_pandas(df)  # raised ArrowInvalid when the AVERAGE row held ""
    assert "AVERAGE" in delay_csv(comp)
