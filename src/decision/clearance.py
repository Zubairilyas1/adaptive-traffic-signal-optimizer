"""Kinematic change and clearance intervals (ITE, Traffic Engineering Handbook).

Yellow change interval - the time a driver at the critical distance needs to
either stop comfortably or proceed (eliminates the dilemma zone):

    Y = t_r + v / (2a + 2 g G)

All-red clearance interval - time for a vehicle that entered on the last
instant of yellow to clear the conflict area:

    R = (W + L) / v

    t_r  perception-reaction time        1.0 s
    v    approach speed                  m/s (85th percentile or speed limit)
    a    comfortable deceleration        3.05 m/s^2 (10 ft/s^2)
    g    gravity                         9.81 m/s^2
    G    approach grade                  decimal, +uphill / -downhill
    W    stop line to far conflict edge  m
    L    design vehicle length           6.1 m (20 ft)

Results are bounded to the 3-6 s yellow range in common practice (MUTCD
guidance) and to [0, 6] s all-red.
"""

from __future__ import annotations

GRAVITY = 9.81
REACTION_TIME_S = 1.0
COMFORT_DECEL_MPS2 = 3.05
DESIGN_VEHICLE_LENGTH_M = 6.1

MIN_YELLOW_S, MAX_YELLOW_S = 3.0, 6.0
MAX_ALL_RED_S = 6.0


def ite_yellow_s(
    approach_speed_kmh: float,
    grade: float = 0.0,
    reaction_s: float = REACTION_TIME_S,
    decel_mps2: float = COMFORT_DECEL_MPS2,
) -> float:
    """ITE yellow change interval Y = t_r + v / (2a + 2gG), bounded to [3, 6] s."""
    if approach_speed_kmh <= 0:
        raise ValueError("approach_speed_kmh must be positive")
    v = approach_speed_kmh / 3.6
    denom = 2.0 * decel_mps2 + 2.0 * GRAVITY * grade
    if denom <= 0:
        raise ValueError("grade too steep downhill for the assumed deceleration")
    y = reaction_s + v / denom
    return min(MAX_YELLOW_S, max(MIN_YELLOW_S, y))


def ite_all_red_s(
    approach_speed_kmh: float,
    crossing_width_m: float,
    vehicle_length_m: float = DESIGN_VEHICLE_LENGTH_M,
) -> float:
    """ITE all-red clearance R = (W + L) / v, bounded to [0, 6] s."""
    if approach_speed_kmh <= 0:
        raise ValueError("approach_speed_kmh must be positive")
    if crossing_width_m < 0:
        raise ValueError("crossing_width_m must be non-negative")
    v = approach_speed_kmh / 3.6
    return min(MAX_ALL_RED_S, (crossing_width_m + vehicle_length_m) / v)


# Design defaults used across the controllers (urban arterial, level grade).
DESIGN_THROUGH_SPEED_KMH = 50.0   # speed limit on through approaches
THROUGH_CROSSING_M = 20.0         # stop line -> far edge of conflict area
LEFT_TURN_SPEED_KMH = 30.0        # turning speed for protected lefts
LEFT_TURN_PATH_M = 15.0           # left-turn path to the conflict point

DEFAULT_YELLOW_S = ite_yellow_s(DESIGN_THROUGH_SPEED_KMH)                          # 3.28 s
DEFAULT_ALL_RED_S = ite_all_red_s(DESIGN_THROUGH_SPEED_KMH, THROUGH_CROSSING_M)    # 1.88 s
LEFT_YELLOW_S = ite_yellow_s(LEFT_TURN_SPEED_KMH)                                  # 3.0 s (min bound)
LEFT_ALL_RED_S = ite_all_red_s(LEFT_TURN_SPEED_KMH, LEFT_TURN_PATH_M)              # 2.53 s
