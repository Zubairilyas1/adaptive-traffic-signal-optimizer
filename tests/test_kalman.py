"""Tests for the constant-velocity Kalman filter and metric (IPM) speed estimation."""

from __future__ import annotations

import numpy as np
import pytest

from src.analysis.ipm import IPMTransformer
from src.analysis.kalman import ConstantVelocityKalman
from src.analysis.kinematics import VehicleKinematics


def test_kalman_converges_to_true_velocity_under_noise():
    rng = np.random.default_rng(0)
    kf = ConstantVelocityKalman(sigma_accel=1.0, sigma_meas_m=0.5)
    vx, vy, dt = 8.0, -3.0, 0.1
    for k in range(80):
        t = k * dt
        z = (vx * t + rng.normal(0, 0.5), vy * t + rng.normal(0, 0.5))
        kf.step(z, dt)
    assert kf.velocity[0] == pytest.approx(vx, abs=1.0)
    assert kf.velocity[1] == pytest.approx(vy, abs=1.0)


def test_kalman_speed_is_less_noisy_than_frame_differencing():
    rng = np.random.default_rng(1)
    kf = ConstantVelocityKalman(sigma_accel=1.0, sigma_meas_m=0.5)
    v, dt = 10.0, 0.1
    raw, filt, prev = [], [], None
    for k in range(100):
        z = (v * k * dt + rng.normal(0, 0.5), 0.0)
        kf.step(z, dt)
        if prev is not None and k > 20:
            raw.append(abs(z[0] - prev) / dt)
            filt.append(kf.speed_mps)
        prev = z[0]
    assert np.std(filt) < 0.25 * np.std(raw)


def _pixel_track(ipm: IPMTransformer, y0_m: float, speed_mps: float, n: int = 15, dt: float = 0.2):
    """Pixel positions of a vehicle driving toward the stop line at constant ground speed."""
    return [ipm.ground_to_pixel(3.5, y0_m - speed_mps * k * dt) for k in range(n)], dt


def test_ipm_speed_is_perspective_invariant_while_flat_scale_is_not():
    """Same real speed (10 m/s = 36 km/h) near vs. far from the camera.

    A flat px->m scale reports very different speeds because a far vehicle
    moves fewer pixels per metre; the homography + Kalman estimate does not.
    """
    ipm = IPMTransformer()
    speeds_ipm, speeds_flat = [], []
    for y0 in (28.0, 10.0):  # far, near (metres from stop line; default plane is 30 m deep)
        track, dt = _pixel_track(ipm, y0, 10.0, n=10)
        v_ipm = VehicleKinematics(1, "car", ground_fn=ipm.pixel_to_ground)
        v_flat = VehicleKinematics(2, "car")
        for k, (u, v) in enumerate(track):
            v_ipm.update((u, v), k * dt)
            v_flat.update((u, v), k * dt)
        speeds_ipm.append(v_ipm.speed_km_h)
        speeds_flat.append(v_flat.speed_km_h)

    assert speeds_ipm[0] == pytest.approx(36.0, rel=0.1)
    assert speeds_ipm[1] == pytest.approx(36.0, rel=0.1)
    assert max(speeds_flat) / min(speeds_flat) > 1.5
