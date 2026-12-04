"""Constant-velocity Kalman filter for ground-plane vehicle tracking.

State  x = [X, Y, Vx, Vy]^T   (metres, metres/second, ground plane via IPM)
Model  x_k = F(dt) x_{k-1} + w,   w ~ N(0, Q(dt))
Meas.  z_k = H x_k + v,           v ~ N(0, R)

    F(dt) = [[1, 0, dt, 0],        H = [[1, 0, 0, 0],
             [0, 1, 0, dt],             [0, 1, 0, 0]]
             [0, 0, 1,  0],
             [0, 0, 0,  1]]

Process noise is the discrete white-noise-acceleration model: an unknown
acceleration with standard deviation sigma_a acts over each interval, so per axis

    Q_axis = sigma_a^2 * [[dt^4/4, dt^3/2],
                          [dt^3/2, dt^2  ]]

sigma_a ~ 3 m/s^2 covers normal urban acceleration/braking; R reflects the
jitter of the bounding-box ground-contact point after homography (~0.5 m).
Unlike an exponential moving average, the filter weights each measurement by
its uncertainty (Kalman gain), handles irregular frame intervals through dt,
and yields velocity directly as part of the state.
"""

from __future__ import annotations

import numpy as np


class ConstantVelocityKalman:
    """2-D constant-velocity Kalman filter with variable time step."""

    H = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])

    def __init__(
        self,
        sigma_accel: float = 3.0,
        sigma_meas_m: float = 0.5,
        initial_speed_std: float = 10.0,
    ) -> None:
        self.sigma_accel = sigma_accel
        self.R = np.eye(2) * sigma_meas_m**2
        self.initial_speed_std = initial_speed_std
        self.x: np.ndarray | None = None
        self.P: np.ndarray | None = None

    @property
    def initialized(self) -> bool:
        return self.x is not None

    def initialize(self, z: tuple[float, float]) -> None:
        self.x = np.array([z[0], z[1], 0.0, 0.0])
        self.P = np.diag([
            self.R[0, 0], self.R[1, 1],
            self.initial_speed_std**2, self.initial_speed_std**2,
        ])

    def _F(self, dt: float) -> np.ndarray:
        F = np.eye(4)
        F[0, 2] = F[1, 3] = dt
        return F

    def _Q(self, dt: float) -> np.ndarray:
        q = self.sigma_accel**2
        a, b, c = dt**4 / 4.0, dt**3 / 2.0, dt**2
        return q * np.array([
            [a, 0, b, 0],
            [0, a, 0, b],
            [b, 0, c, 0],
            [0, b, 0, c],
        ])

    def predict(self, dt: float) -> None:
        F = self._F(dt)
        self.x = F @ self.x
        self.P = F @ self.P @ F.T + self._Q(dt)

    def update(self, z: tuple[float, float]) -> None:
        y = np.asarray(z, dtype=float) - self.H @ self.x          # innovation
        S = self.H @ self.P @ self.H.T + self.R                    # innovation covariance
        K = self.P @ self.H.T @ np.linalg.inv(S)                   # Kalman gain
        self.x = self.x + K @ y
        self.P = (np.eye(4) - K @ self.H) @ self.P

    def step(self, z: tuple[float, float], dt: float) -> None:
        """Predict over dt then correct with measurement z (initializes on first call)."""
        if not self.initialized:
            self.initialize(z)
            return
        if dt > 0:
            self.predict(dt)
        self.update(z)

    @property
    def position(self) -> tuple[float, float]:
        return float(self.x[0]), float(self.x[1])

    @property
    def velocity(self) -> tuple[float, float]:
        return float(self.x[2]), float(self.x[3])

    @property
    def speed_mps(self) -> float:
        vx, vy = self.velocity
        return float(np.hypot(vx, vy))
