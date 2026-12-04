"""Train a PPO agent for adaptive signal control on the SUMO intersection.

Training design (v2)
--------------------
* Reward = minus the vehicle-seconds of delay accrued during each 5 s decision
  step (halting vehicles + vehicles waiting to enter, summed every simulated
  second, yellow included). This is the integrand of the evaluation metric
  (SUMO timeLoss + departDelay), so the agent optimises what it is judged on.
* Domain randomisation: every episode draws a new random seed AND a new demand
  pattern (scaled typical, uniform random, or one dominant approach). The v1
  agent saw one fixed seed and one demand, so every episode was identical and
  it memorised a single trajectory.
* Training seeds are drawn from [10_000, 2^31); evaluation uses seeds 42-51, so
  test traffic is never seen during training.
* Model selection: an EvalCallback scores the policy on held-out validation
  seeds (1000-1003) under normal and stress demand and keeps the best checkpoint.

Runs on CPU (small MLP; SUMO is the bottleneck), with parallel SUMO processes.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src import config
from src.sumo.env import SumoIntersectionEnv
from src.sumo.network import DEFAULT_DEMAND

STRESS_DEMAND = {"N": 2400, "S": 400, "E": 600, "W": 300}
QUEUE_NORM_V2 = 50.0  # observation scale for v2 (v1 used 20 and saturated)
TRAIN_DIR = config.ROOT / "runs" / "rl_train"


def sample_demand(rng: np.random.Generator) -> dict[str, float]:
    """Mixture of demand patterns used for domain randomisation (veh/h per approach)."""
    mode = rng.random()
    if mode < 0.4:  # typical pattern, scaled
        k = rng.uniform(0.5, 1.2)
        return {a: float(v * k) for a, v in DEFAULT_DEMAND.items()}
    if mode < 0.7:  # unstructured
        return {a: float(rng.uniform(200, 1800)) for a in "NSEW"}
    dominant = rng.choice(list("NSEW"))  # one heavy approach (stress-like)
    return {a: float(rng.uniform(1600, 2600) if a == dominant else rng.uniform(200, 900)) for a in "NSEW"}


def _make_env(rank: int, duration: float, seed: int, reward_mode: str = "delay",
              obs_mode: str = "basic", train_dir: Path = TRAIN_DIR):
    def _init():
        from stable_baselines3.common.monitor import Monitor

        env = SumoIntersectionEnv(
            duration=duration,
            seed=seed + rank,
            label=f"train{rank}",
            reward_mode=reward_mode,
            obs_mode=obs_mode,
            queue_norm=QUEUE_NORM_V2,
            demand_sampler=sample_demand,
            randomize_seed=True,
            out_dir=train_dir / f"env{rank}",
        )
        return Monitor(env)

    return _init


def _make_val_env(duration: float, obs_mode: str = "basic", train_dir: Path = TRAIN_DIR):
    """Held-out validation: alternates normal / stress demand on seeds 1000-1003.

    Always scored with the delay reward (the evaluation metric's integrand), so
    checkpoint selection is comparable whatever reward the agent trains on.
    """
    from stable_baselines3.common.monitor import Monitor

    schedule = [(DEFAULT_DEMAND, 1000), (STRESS_DEMAND, 1001), (DEFAULT_DEMAND, 1002), (STRESS_DEMAND, 1003)]
    counter = {"i": 0}

    def sampler(_rng):
        demand, seed = schedule[counter["i"] % len(schedule)]
        env.seed = seed
        counter["i"] += 1
        return dict(demand)

    env = SumoIntersectionEnv(
        duration=duration, seed=1000, label="val", reward_mode="delay",
        queue_norm=QUEUE_NORM_V2, demand_sampler=sampler, out_dir=train_dir / "val",
        obs_mode=obs_mode,
    )
    return Monitor(env)


def train_ppo(
    timesteps: int = 500_000,
    duration: float = 1200.0,
    seed: int = 7,
    n_envs: int = 8,
    out: Path | None = None,
    device: str = "cpu",
    verbose: int = 1,
    eval_freq_steps: int = 25_000,
    reward_mode: str = "delay",
    obs_mode: str = "basic",
    gamma: float = 0.99,
    train_dir: Path | None = None,
    norm_reward: bool = False,
    init_model: Path | None = None,
    vec: str = "subproc",
) -> Path:
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import EvalCallback
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv, VecNormalize

    out = Path(out or (config.MODELS_DIR / "ppo_traffic_v2"))
    out.parent.mkdir(parents=True, exist_ok=True)
    train_dir = Path(train_dir or TRAIN_DIR)
    train_dir.mkdir(parents=True, exist_ok=True)

    env_fns = [_make_env(i, duration, seed * 1000, reward_mode, obs_mode, train_dir) for i in range(n_envs)]
    # "dummy": all envs in this process (torch is loaded once). Each SubprocVecEnv worker
    # loads torch + CUDA DLLs and reserves GBs of commit memory; on a busy machine
    # that fails with "paging file too small". SUMO still runs as separate processes.
    venv = DummyVecEnv(env_fns) if vec == "dummy" else SubprocVecEnv(env_fns)
    val_env = DummyVecEnv([lambda: _make_val_env(duration, obs_mode, train_dir)])
    if norm_reward:
        # Scale rewards by a running estimate of the return's std so the value
        # function can fit them; observations are already in [0, 1] and are not
        # normalised, so the saved policy needs no statistics at inference time.
        venv = VecNormalize(venv, norm_obs=False, norm_reward=True, gamma=gamma)
        val_env = VecNormalize(val_env, training=False, norm_obs=False, norm_reward=False)

    if init_model is not None:
        # Continue training an earlier checkpoint (same env/obs/reward settings).
        model = PPO.load(str(init_model), env=venv, device=device, verbose=verbose)
    else:
        model = PPO(
            "MlpPolicy",
            venv,
            verbose=verbose,
            seed=seed,
            device=device,
            n_steps=512,          # per env -> 4096 transitions per update
            batch_size=256,
            n_epochs=10,
            learning_rate=3e-4,
            gamma=gamma,          # 5 s steps: 0.99 -> ~8 min horizon, 0.95 -> ~100 s
            gae_lambda=0.95,
            ent_coef=0.01,
            clip_range=0.2,
            tensorboard_log=None,
        )
    best_dir = train_dir / "best"
    callback = EvalCallback(
        val_env,
        n_eval_episodes=4,
        eval_freq=max(1, eval_freq_steps // n_envs),
        best_model_save_path=str(best_dir),
        log_path=str(train_dir / "eval_log"),
        deterministic=True,
        verbose=1,
    )
    model.learn(total_timesteps=timesteps, callback=callback, progress_bar=False,
                reset_num_timesteps=init_model is None)
    model.save(str(train_dir / "final"))

    best = best_dir / "best_model.zip"
    chosen = PPO.load(str(best if best.exists() else train_dir / "final.zip"), device="cpu")
    chosen.save(str(out))
    venv.close()
    val_env.close()
    return out
