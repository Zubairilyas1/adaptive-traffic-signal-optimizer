"""Inverse Perspective Mapping (IPM) & Real-World Metric Calibration.

Transforms camera perspective pixel coordinates (u, v) into planar ground-plane
world coordinates (X, Y) in meters via 4-point homography.

This solves Flaw #6: perspective distortion where distant queues appear
microscopic in pixels, and enables calculating physical queue backlogs in meters.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, Tuple
import cv2
import numpy as np

Point2D = Tuple[float, float]


@dataclass
class IPMCalibration:
    """4-point calibration mapping camera image pixels to ground meters.

    Points order: [Top-Left, Top-Right, Bottom-Right, Bottom-Left]
    """
    image_points: list[Point2D]
    ground_points: list[Point2D]  # (X_meters, Y_meters)
    stopline_ground_y: float = 0.0  # Y coordinate of stopline in meters


class IPMTransformer:
    """Calculates planar homography matrix and converts between pixels and meters."""

    def __init__(self, calibration: Optional[IPMCalibration] = None, img_shape: Tuple[int, int] = (768, 432)):
        self.img_width, self.img_height = img_shape
        if calibration is None:
            # Default camera perspective trapezoid for standard intersection viewing angle
            self.calibration = self._default_calibration(self.img_width, self.img_height)
        else:
            self.calibration = calibration

        self._homography: Optional[np.ndarray] = None
        self._inv_homography: Optional[np.ndarray] = None
        self._compute_matrices()

    def _default_calibration(self, w: int, h: int) -> IPMCalibration:
        """Heuristic (UNCALIBRATED) ground plane: a 7 m x 30 m approach.

        Only a placeholder until the operator enters four surveyed points; metric
        outputs are approximate. 30 m is a typical visible approach depth for an
        intersection camera (the earlier 50 m made speeds roughly 1.7x too high).
        """
        src = [
            (float(w * 0.35), float(h * 0.25)),  # Top-left (far)
            (float(w * 0.65), float(h * 0.25)),  # Top-right (far)
            (float(w * 0.85), float(h * 0.95)),  # Bottom-right (near stopline)
            (float(w * 0.15), float(h * 0.95)),  # Bottom-left (near stopline)
        ]
        # Real-world metric frame: (X width in meters: 0 to 7.0m, Y distance in meters: 0 to 30.0m)
        dst = [
            (0.0, 30.0),    # Far left (30m away)
            (7.0, 30.0),    # Far right (30m away)
            (7.0, 0.0),     # Near right (at stopline, Y=0m)
            (0.0, 0.0),     # Near left (at stopline, Y=0m)
        ]
        return IPMCalibration(image_points=src, ground_points=dst, stopline_ground_y=0.0)

    @classmethod
    def from_survey(
        cls,
        image_points: Sequence[Point2D],
        road_width_m: float,
        length_m: float,
        img_shape: Tuple[int, int],
    ) -> "IPMTransformer":
        """Calibrate from 4 surveyed points on the road surface.

        image_points: pixel corners of a road rectangle in the order
            [far-left, far-right, near-right, near-left]; the near edge lies on
            the stop line. road_width_m / length_m: its real width and the
            distance from the stop line to the far edge.
        """
        if road_width_m <= 0 or length_m <= 0:
            raise ValueError("road width and length must be positive")
        pts = np.asarray(image_points, dtype=np.float64)
        if pts.shape != (4, 2):
            raise ValueError("exactly 4 image points are required")
        # Reject self-intersecting or collinear quads (they give a singular homography).
        cross = []
        for i in range(4):
            a, b, c = pts[i], pts[(i + 1) % 4], pts[(i + 2) % 4]
            cross.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
        if not (all(z > 1e-6 for z in cross) or all(z < -1e-6 for z in cross)):
            raise ValueError("the 4 points must form a convex quadrilateral in the order "
                             "far-left, far-right, near-right, near-left")
        ground = [(0.0, float(length_m)), (float(road_width_m), float(length_m)),
                  (float(road_width_m), 0.0), (0.0, 0.0)]
        calib = IPMCalibration(image_points=[(float(x), float(y)) for x, y in pts],
                               ground_points=ground, stopline_ground_y=0.0)
        return cls(calibration=calib, img_shape=img_shape)

    def to_dict(self) -> dict:
        return {"image_points": [list(p) for p in self.calibration.image_points],
                "ground_points": [list(p) for p in self.calibration.ground_points],
                "stopline_ground_y": self.calibration.stopline_ground_y,
                "img_shape": [self.img_width, self.img_height]}

    @classmethod
    def from_dict(cls, d: dict) -> "IPMTransformer":
        calib = IPMCalibration(image_points=[tuple(p) for p in d["image_points"]],
                               ground_points=[tuple(p) for p in d["ground_points"]],
                               stopline_ground_y=float(d.get("stopline_ground_y", 0.0)))
        return cls(calibration=calib, img_shape=tuple(d["img_shape"]))

    def _compute_matrices(self) -> None:
        src = np.array(self.calibration.image_points, dtype=np.float32)
        dst = np.array(self.calibration.ground_points, dtype=np.float32)
        if len(src) != 4 or len(dst) != 4:
            raise ValueError("IPM calibration requires exactly 4 correspondence points.")
        self._homography = cv2.getPerspectiveTransform(src, dst)
        self._inv_homography = np.linalg.inv(self._homography)

    def pixel_to_ground(self, u: float, v: float) -> Tuple[float, float]:
        """Convert pixel coordinate (u, v) to ground coordinate (X_meters, Y_meters).

        Points BEYOND THE FAR EDGE of the calibrated area are clipped to it plus a
        10% margin: a homography extrapolated towards the horizon stretches one
        pixel over many metres (0.62 m/px at the top of the frame), which produced
        400 km/h speeds. The near side is not clipped: vehicles legitimately cross
        the stop line, and extrapolation towards the camera is well behaved.
        """
        pt = np.array([[[float(u), float(v)]]], dtype=np.float32)
        warped = cv2.perspectiveTransform(pt, self._homography)
        x_m, y_m = (float(c) for c in warped[0][0])
        ys = [p[1] for p in self.calibration.ground_points]
        far = max(ys) + 0.1 * (max(ys) - min(ys))
        if y_m > far or not np.isfinite(y_m):
            y_m = far
        return x_m, y_m

    def ground_to_pixel(self, x_m: float, y_m: float) -> Tuple[float, float]:
        """Convert ground metric coordinate (X_meters, Y_meters) to image pixel (u, v)."""
        pt = np.array([[[float(x_m), float(y_m)]]], dtype=np.float32)
        warped = cv2.perspectiveTransform(pt, self._inv_homography)
        u, v = warped[0][0]
        return float(u), float(v)

    def distance_to_stopline_meters(self, bbox: Sequence[float]) -> float:
        """Calculate the distance in physical meters from the vehicle contact point to stopline."""
        # Contact point is bottom-center of bounding box
        u = (bbox[0] + bbox[2]) / 2.0
        v = bbox[3]
        _, y_m = self.pixel_to_ground(u, v)
        dist = abs(y_m - self.calibration.stopline_ground_y)
        return float(max(0.0, dist))

    def compute_queue_length_meters(self, halted_bboxes: Iterable[Sequence[float]]) -> float:
        """Calculate spatial physical queue length in meters back from the stopline.

        Measures the span to the furthest stopped vehicle in the queue.
        """
        boxes = list(halted_bboxes)
        if not boxes:
            return 0.0
        distances = [self.distance_to_stopline_meters(box) for box in boxes]
        return float(max(distances))

    def warp_perspective(
        self,
        image: np.ndarray,
        out_size: Tuple[int, int] = (300, 600),
    ) -> np.ndarray:
        """Warp image into an orthographic Bird's-Eye View (BEV)."""
        out_w, out_h = out_size
        src = np.array(self.calibration.image_points, dtype=np.float32)
        dst = np.array([
            [0, 0],
            [out_w - 1, 0],
            [out_w - 1, out_h - 1],
            [0, out_h - 1],
        ], dtype=np.float32)
        m_bev = cv2.getPerspectiveTransform(src, dst)
        return cv2.warpPerspective(image, m_bev, (out_w, out_h), flags=cv2.INTER_LINEAR)

    def draw_calibration_polygon(
        self,
        image: np.ndarray,
        color: Tuple[int, int, int] = (0, 240, 255),
        thickness: int = 2,
    ) -> np.ndarray:
        """Draw 4-point calibration trapezoid boundary onto image."""
        overlay = image.copy()
        pts = np.array(self.calibration.image_points, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(overlay, [pts], isClosed=True, color=color, thickness=thickness)
        for pt in self.calibration.image_points:
            cv2.circle(overlay, (int(pt[0]), int(pt[1])), 4, (0, 255, 157), -1)
        return overlay
