"""Training-environment properties behind the v2 PPO agent."""

from __future__ import annotations

import numpy as np

from src.rl.train import sample_demand
from src.sumo.env import SumoIntersectionEnv


def _departures(seed: int, tmp_path) -> int:
    env = SumoIntersectionEnv(duration=300, seed=seed, label=f"dep{seed}", out_dir=tmp_path / f"s{seed}")
    env.reset(seed=seed)
    departed = 0
    while True:
        _, _, term, _, _ = env.step(0)
        departed += env.conn.simulation.getDepartedNumber()
        if term:
            break
    env.close()
    return departed


def test_different_seeds_give_different_demand(tmp_path):
    """Bernoulli arrivals: seeds must change the traffic (vehsPerHour did not)."""
    counts = {_departures(s, tmp_path) for s in (1, 2, 3)}
    assert len(counts) > 1


def test_delay_reward_is_nonpositive_and_counts_every_second(tmp_path):
    env = SumoIntersectionEnv(duration=200, seed=5, label="rew", reward_mode="delay", out_dir=tmp_path / "r")
    env.reset()
    rewards = []
    for _ in range(30):
        _, r, term, _, _ = env.step(0)  # never switch -> red approaches pile up
        rewards.append(r)
        if term:
            break
    env.close()
    assert all(r <= 0 for r in rewards)
    assert rewards[-1] < rewards[0]  # delay grows while one direction is held on red


def test_sample_demand_covers_valid_range():
    rng = np.random.default_rng(0)
    for _ in range(200):
        d = sample_demand(rng)
        assert set(d) == set("NSEW")
        assert all(100 <= v <= 2600 for v in d.values())


def test_rich_observation_is_bounded_and_does_not_saturate(tmp_path):
    """Rich obs: 12 features in [0, 1]; log scaling keeps big queues distinguishable."""
    env = SumoIntersectionEnv(duration=300, seed=3, label="rich", obs_mode="rich",
                              demand={"N": 2400, "S": 2400, "E": 200, "W": 200}, out_dir=tmp_path / "o")
    obs, _ = env.reset()
    assert obs.shape == (12,)
    seen = []
    for _ in range(40):
        obs, _, term, _, _ = env.step(0)  # hold N-S green: E-W stays red and builds up
        assert np.all((obs >= 0.0) & (obs <= 1.0))
        seen.append(obs.copy())
        if term:
            break
    env.close()
    seen = np.array(seen)
    assert len(np.unique(seen[:, :8].round(4), axis=0)) > 5  # features keep changing (no clipping plateau)


def test_tripinfo_counts_vehicles_that_never_entered(tmp_path):
    """Regression: vehicles still waiting to be inserted at the end must be in the delay metric."""
    from src.rl.evaluate import trip_delay_metrics

    env = SumoIntersectionEnv(demand={"N": 3000, "S": 3000, "E": 3000, "W": 3000}, duration=200, seed=1,
                              label="undep", tripinfo_path=str(tmp_path / "t.xml"), out_dir=tmp_path / "n")
    env.reset()
    done = False
    while not done:
        _, _, done, _, _ = env.step(0)
    pending = len(env.conn.simulation.getPendingVehicles())
    departed = env.conn.simulation.getDepartedNumber()  # this step only; use tripinfo totals below
    env.close()
    m = trip_delay_metrics(tmp_path / "t.xml")
    assert pending > 50  # the scenario really is oversaturated
    assert m["unfinished"] >= pending  # never-inserted vehicles are counted as unfinished
    assert departed >= 0


def test_switch_has_ite_yellow_then_all_red_and_permissive_lefts(tmp_path):
    """H2 / L8: the RL env had a 3 s yellow, no all-red, and priority 'G' for opposed lefts."""
    from src.decision.clearance import DEFAULT_ALL_RED_S, DEFAULT_YELLOW_S

    env = SumoIntersectionEnv(duration=120, seed=1, label="clr", out_dir=tmp_path / "c")
    env.reset()
    states = []
    orig = env._sim_second

    def rec():
        orig()
        states.append(env.conn.trafficlight.getRedYellowGreenState(env.tls_id))

    env._sim_second = rec
    for _ in range(3):
        env.step(0)
    env.step(1)  # switch
    env.close()
    kinds = ["Y" if "y" in s else ("R" if set(s) == {"r"} else "G") for s in states]
    runs = []
    for k in kinds:
        if runs and runs[-1][0] == k:
            runs[-1][1] += 1
        else:
            runs.append([k, 1])
    seq = [k for k, _ in runs]
    assert seq[:4] == ["G", "Y", "R", "G"], runs
    assert runs[1][1] >= DEFAULT_YELLOW_S and runs[2][1] >= DEFAULT_ALL_RED_S
    green = next(s for s in states if "G" in s)
    assert "g" in green  # opposed left turns are permissive


def test_episode_ends_exactly_at_duration(tmp_path):
    """L7: the last step overran the configured duration (304 vs 300 s)."""
    env = SumoIntersectionEnv(duration=103, seed=1, label="dur", out_dir=tmp_path / "d")
    env.reset()
    done = False
    while not done:
        _, _, done, _, info = env.step(0)
    env.close()
    assert info["time"] <= 103 + 1  # +1: the initial simulationStep in reset()
