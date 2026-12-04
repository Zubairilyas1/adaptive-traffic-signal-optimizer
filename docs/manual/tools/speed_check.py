"""Per-track ground speeds on the road video: surveyed calibration vs heuristic default."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, r"D:/5th Semester/2.AI/Project")
from src.analysis import kinematics as K
from src.analysis.ipm import IPMTransformer
from src.inference.analyze_video import count_clip
from src.models.detector import VehicleDetector
from app.utils import rois_from_json

ROOT = Path(r"D:/5th Semester/2.AI/Project")
video = ROOT / "data/youtube/road_majek_60s.mp4"
rois = rois_from_json((ROOT / "data/youtube/road_majek_rois.json").read_text())
surveyed = IPMTransformer.from_dict(json.loads((ROOT / "data/calibrations/studio01_road_majek_60s.json").read_text()))
det = VehicleDetector(weights=ROOT / "models/yolov8n_traffic_best.pt")

speeds = {}
orig = K.KinematicLaneCounter.update
def spy(self, dets, timestamp, frame_size=None):
    snap = orig(self, dets, timestamp, frame_size=frame_size)
    for tid, v in self.vehicles.items():
        g = getattr(v, "_last_ground", None)
        if g is not None and 0.0 <= g[0] <= 7.0 and 2.0 <= g[1] <= 33.0:   # inside the surveyed rectangle
            speeds.setdefault(tid, []).append(v.speed_km_h)
    return snap
K.KinematicLaneCounter.update = spy

for name, ipm in (("surveyed 4-point", surveyed),):
    speeds.clear()
    c = count_clip(det, str(video), rois, stride=1, ipm=ipm)
    med = [float(np.median(v[len(v)//3:])) for v in speeds.values() if len(v) >= 10]  # skip Kalman warm-up
    med = np.array(med)
    print(f"{name:<18} tracks={len(med)}  median={np.median(med):.1f} km/h  IQR=[{np.percentile(med,25):.1f}, {np.percentile(med,75):.1f}]  p90={np.percentile(med,90):.1f}")
