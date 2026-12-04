"""ROIs are fitted to the real frame size (tracker M2)."""

from __future__ import annotations

from src import config
from src.analysis.roi import fit_rois_to_frame, load_rois, roi_source_size

PRESET = config.ROOT / "configs" / "rois" / "preset_fourway_crossroad.json"  # drawn at 1280x720


def test_preset_is_scaled_into_a_smaller_frame():
    rois = load_rois(PRESET)
    assert roi_source_size(PRESET) == (1280, 720)
    fitted = fit_rois_to_frame(rois, PRESET, 768, 432)
    xs = [x for r in fitted for x, _ in r.polygon]
    ys = [y for r in fitted for _, y in r.polygon]
    assert max(xs) <= 768 and max(ys) <= 432  # unscaled preset reached x=1200+, y=700
    assert max(x for r in rois for x, _ in r.polygon) > 768


def test_same_resolution_is_untouched():
    rois = load_rois(PRESET)
    assert fit_rois_to_frame(rois, PRESET, 1280, 720) is rois
