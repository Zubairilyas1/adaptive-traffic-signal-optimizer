"""Unit tests for Live PPO Policy Engine, Observation Assembler, and NEMA Actuator."""

from __future__ import annotations

import numpy as np
import pytest

from src.rl.live_policy import (
    LivePolicyActuator,
    LivePPOController,
    LiveSignalAspect,
    PolicyDecision,
    assemble_observation,
)


def test_assemble_observation():
    # Test dictionary input
    queues_dict = {"North": 10.0, "South": 5.0, "East": 0.0, "West": 20.0}
    obs = assemble_observation(queues_dict, active_phase=1, elapsed_green=30.0)

    assert obs.shape == (6,)
    assert obs.dtype == np.float32
    assert np.isclose(obs[0], 0.5)  # 10 / 20
    assert np.isclose(obs[1], 0.25)  # 5 / 20
    assert np.isclose(obs[2], 0.0)  # 0 / 20
    assert np.isclose(obs[3], 1.0)  # 20 / 20
    assert np.isclose(obs[4], 1.0)  # phase 1
    assert np.isclose(obs[5], 0.5)  # 30 / 60

    # Test queue clipping
    obs_clipped = assemble_observation([40.0, 0.0, 0.0, 0.0], active_phase=0, elapsed_green=90.0)
    assert np.isclose(obs_clipped[0], 1.0)  # clamped at 1.0
    assert np.isclose(obs_clipped[5], 1.0)  # clamped at 1.0


def test_live_ppo_controller():
    controller = LivePPOController()
    assert controller.is_available is True

    obs = np.array([0.5, 0.4, 0.1, 0.0, 0.0, 0.3], dtype=np.float32)
    action, conf, probs = controller.predict(obs)

    assert action in (0, 1)
    assert 0.0 <= conf <= 1.0
    assert len(probs) == 2
    assert np.isclose(probs.sum(), 1.0, atol=1e-4)


def test_live_policy_actuator_fixed_time():
    actuator = LivePolicyActuator(
        controller_type="fixed",
        min_green=5.0,
        fixed_green=10.0,
        yellow_time=2.0,
        all_red_time=1.0,
    )
    actuator.reset(phase=0)

    # Step during green (0 to 9s)
    for _ in range(9):
        dec = actuator.step([0, 0, 0, 0], dt=1.0)
        assert dec.active_aspect == LiveSignalAspect.GREEN
        assert dec.action == 0
        assert dec.active_phase == 0

    # Step at 10s: fixed green expires -> triggers yellow
    dec10 = actuator.step([0, 0, 0, 0], dt=1.0)
    assert dec10.action == 1
    assert dec10.active_aspect == LiveSignalAspect.YELLOW

    # Step 11s: in yellow (1s elapsed)
    dec11 = actuator.step([0, 0, 0, 0], dt=1.0)
    assert dec11.active_aspect == LiveSignalAspect.YELLOW

    # Step 12s: yellow expires (2s elapsed) -> all-red
    dec12 = actuator.step([0, 0, 0, 0], dt=1.0)
    assert dec12.active_aspect == LiveSignalAspect.ALL_RED

    # Step 13s: all-red expires (1s elapsed) -> new green opened for Phase 1!
    dec13 = actuator.step([0, 0, 0, 0], dt=1.0)
    assert dec13.active_aspect == LiveSignalAspect.GREEN
    assert dec13.active_phase == 1
    assert dec13.switched is True
    assert dec13.green_elapsed_s == 0.0


def test_live_policy_actuator_min_green_clamp():
    actuator = LivePolicyActuator(
        controller_type="ppo",
        min_green=10.0,
        yellow_time=3.0,
        all_red_time=1.0,
    )
    actuator.reset(phase=0)

    # Force a queue state where PPO wants to switch immediately
    heavy_cross = [0.0, 0.0, 15.0, 15.0]

    # At t=2.0s: PPO raw_action may be 1, but must be clamped by min_green
    for _ in range(2):
        dec = actuator.step(heavy_cross, dt=1.0)

    if dec.raw_action == 1:
        assert dec.action == 0
        assert "CLAMPED" in dec.rationale

    # Advance until min_green (10.0s) is satisfied
    for _ in range(8):
        dec = actuator.step(heavy_cross, dt=1.0)

    # Once min_green satisfied, if PPO requests switch, it should initiate yellow
    if dec.raw_action == 1:
        assert dec.active_aspect == LiveSignalAspect.YELLOW
        assert dec.action == 1


def test_live_policy_actuator_hot_swap():
    actuator = LivePolicyActuator(controller_type="fixed")
    assert actuator.controller_type == "fixed"

    actuator.set_controller("actuated")
    assert actuator.controller_type == "actuated"

    actuator.set_controller("ppo")
    assert actuator.controller_type == "ppo"

    actuator.set_controller("dual_regime")
    assert actuator.controller_type == "dual_regime"


def test_live_policy_preemption():
    from src.analysis.preemption import PreemptionRequest

    actuator = LivePolicyActuator(controller_type="fixed", fixed_green=30.0)
    actuator.reset(phase=0)

    # Currently Phase 0 (North-South) is green
    dec1 = actuator.step([0, 0, 0, 0], dt=1.0)
    assert dec1.active_aspect == LiveSignalAspect.GREEN
    assert dec1.active_phase == 0

    # Emergency vehicle arrives on East approach (Phase 1)
    req = PreemptionRequest(
        track_id=777,
        vehicle_class="ambulance",
        approach="East",
        speed_km_h=60.0,
        distance_to_stopline_m=50.0,
        eta_seconds=3.0,
        timestamp=2.0,
    )
    actuator.request_preemption(req)

    # Next step must immediately initiate CLEARING
    dec2 = actuator.step([0, 0, 0, 0], dt=1.0)
    assert dec2.preemption_active is True
    assert dec2.active_aspect in (LiveSignalAspect.YELLOW, LiveSignalAspect.ALL_RED)

    # Advance through clearance into emergency green (ITE yellow + all-red, ~5.2 s total)
    import math
    clearance_s = actuator.preemption.yellow_clearance_s + actuator.preemption.all_red_clearance_s
    for _ in range(math.ceil(clearance_s)):
        dec_clear = actuator.step([0, 0, 0, 0], dt=1.0)

    # Now Phase 1 (East-West) must be holding emergency green!
    assert dec_clear.active_phase == 1
    assert dec_clear.active_aspect == LiveSignalAspect.GREEN
    assert dec_clear.preemption_active is True
    assert dec_clear.policy_name == "PREEMPTION"


def test_live_policy_dual_regime_gating():
    actuator = LivePolicyActuator(controller_type="dual_regime", min_green=5.0, max_green=40.0)
    actuator.reset(phase=0)

    # Moderate demand -> Undersaturated regime
    dec_mod = actuator.step([4.0, 3.0, 2.0, 1.0], dt=1.0)
    assert dec_mod.regime == "Undersaturated (Webster Delay-Minimization)"

    # Extreme bottleneck backlog on North/South (total queue = 30.0 PCU >= 25.0 threshold)
    heavy_ns = [16.0, 14.0, 2.0, 1.0]
    dec_gate = actuator.step(heavy_ns, dt=1.0)
    assert dec_gate.regime == "Oversaturated (Anti-Spillback Gating)"
    assert "GATING FLUSH" in dec_gate.rationale
    assert dec_gate.action == 0  # Hold green to flush bottleneck!


def test_observation_accepts_any_key_spelling():
    """L4: lowercase keys silently became zero queues."""
    from src.rl.live_policy import assemble_observation

    a = assemble_observation({"N": 10, "S": 4, "E": 2, "W": 0})
    for keys in ({"n": 10, "s": 4, "e": 2, "w": 0}, {"north": 10, "South": 4, "EAST": 2, "west": 0}):
        assert (assemble_observation(keys) == a).all()


# ---------------- R1: PPO v2 (rich observation) deployed live ----------------

def test_live_controller_loads_v2_with_rich_observation():
    from src.rl.live_policy import RICH_OBS_DIM, default_ppo_model_path

    controller = LivePPOController()
    assert controller.model_path == default_ppo_model_path()
    assert controller.model_path.name == "ppo_traffic_v2.zip"
    assert controller.obs_dim == RICH_OBS_DIM
    # a 6-feature playground vector is converted, not rejected
    act, conf, probs = controller.predict(np.array([0.5, 0.4, 0.1, 0.0, 0.0, 0.3], dtype=np.float32))
    assert act in (0, 1) and np.isclose(probs.sum(), 1.0, atol=1e-4)


def test_rich_observation_matches_the_training_env_layout():
    """Same features and scaling as TrafficSignalEnv._observation(obs_mode="rich")."""
    from src.rl.live_policy import assemble_rich_observation

    lg = lambda x: min(1.0, np.log1p(x) / np.log1p(500.0))  # noqa: E731
    obs = assemble_rich_observation({"North": 12, "S": 0, "E": 3, "W": 40}, active_phase=1,
                                    elapsed_green=12.0, counts={"N": 20, "S": 2, "E": 3, "W": 41},
                                    pending=7, min_green=10.0)
    expected = [lg(12), lg(0), lg(3), lg(40), lg(20), lg(2), lg(3), lg(41), lg(7), 1.0, 0.2, 1.0]
    assert obs.shape == (12,)
    assert np.allclose(obs, expected, atol=1e-6)
    # without counts the queue is used as a lower bound for the vehicle count
    no_counts = assemble_rich_observation([5, 0, 0, 0], elapsed_green=3.0)
    assert no_counts[4] == no_counts[0] and no_counts[11] == 0.0


def test_ppo_is_queried_on_the_5s_training_grid_not_every_tick():
    """The agent was trained with 5 s decisions; the live 1 s loop used to query it every tick."""
    actuator = LivePolicyActuator(controller_type="ppo", min_green=10.0)
    calls = []

    def fake_predict(obs):
        calls.append(actuator.green_elapsed_s)
        return 0, 0.9, np.array([0.9, 0.1], dtype=np.float32)

    actuator.ppo.predict = fake_predict
    for _ in range(20):
        actuator.step({"N": 3, "S": 3, "E": 1, "W": 1}, dt=1.0)
    assert calls == [5.0, 10.0, 15.0, 20.0]  # same grid as TrafficSignalEnv (delta_time 5 s)


def test_ppo_decision_grid_restarts_with_each_new_green():
    actuator = LivePolicyActuator(controller_type="ppo", min_green=10.0)
    calls = []

    def fake_predict(obs):
        calls.append((actuator.active_phase, actuator.green_elapsed_s))
        return (1 if actuator.green_elapsed_s >= 10 else 0), 0.9, np.array([0.1, 0.9], dtype=np.float32)

    actuator.ppo.predict = fake_predict
    for _ in range(30):
        actuator.step({"N": 3, "S": 3, "E": 1, "W": 1}, dt=1.0)
    first_new_green = [c for c in calls if c[0] == 1]
    assert first_new_green and first_new_green[0][1] == 5.0
