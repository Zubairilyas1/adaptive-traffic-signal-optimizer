"""Live Reinforcement Learning Signal Policy and NEMA Clearance Actuator.

Executes learned PPO policy weights or classical baselines in real time:
- Builds the observation the loaded PPO model expects: 6 basic features (v1) or 12 rich,
  log-scaled features (v2), from camera PCU queues or TraCI
- Computes policy probabilities, confidence, and human-readable decision rationales
- Enforces NEMA clearance intervals (min-green, yellow clearance, all-red)
- Integrates bi-directionally with TraCI and hardware controller bridges
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Tuple, Union

import numpy as np

from src import config
from src.decision.clearance import DEFAULT_ALL_RED_S, DEFAULT_YELLOW_S
from src.analysis.preemption import (
    PreemptionCoordinator,
    PreemptionRequest,
    PreemptionState,
)

logger = logging.getLogger(__name__)

# Canonically ordered approaches for 6D observation vector: [Q_N, Q_S, Q_E, Q_W, phase, green_ratio]
OBS_APPROACHES = ("N", "S", "E", "W")


class LiveSignalAspect(Enum):
    GREEN = "green"
    YELLOW = "yellow"
    ALL_RED = "all_red"


@dataclass
class PolicyDecision:
    """Detailed output from a policy evaluation step."""

    action: int  # Actuated action: 0 = hold green, 1 = initiate phase switch
    raw_action: int  # Unclamped policy prediction before safety rules
    policy_name: str  # "PPO", "Rule-Based", or "Fixed-Time"
    active_phase: int  # Current active phase index (0: N-S, 1: E-W)
    active_aspect: LiveSignalAspect  # Current signal aspect (GREEN, YELLOW, ALL_RED)
    green_elapsed_s: float  # Elapsed green time for current phase
    time_in_state_s: float  # Time spent in current aspect (green, yellow, or all-red)
    observation: np.ndarray  # The 6D state vector evaluated
    probabilities: np.ndarray  # Action probabilities [P(hold), P(switch)]
    confidence: float  # Confidence of chosen action (0.0 to 1.0)
    rationale: str  # Human-interpretable reasoning for this decision
    switched: bool = False  # True on the exact step where green phase switched
    preemption_active: bool = False  # True if emergency vehicle preemption is active
    regime: Optional[str] = None  # Optimization regime ("Undersaturated", "Near-Capacity", "Gating")

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "raw_action": self.raw_action,
            "policy_name": self.policy_name,
            "active_phase": self.active_phase,
            "active_aspect": self.active_aspect.value,
            "green_elapsed_s": round(self.green_elapsed_s, 2),
            "time_in_state_s": round(self.time_in_state_s, 2),
            "observation": [round(float(x), 4) for x in self.observation],
            "probabilities": [round(float(p), 4) for p in self.probabilities],
            "confidence": round(float(self.confidence), 4),
            "rationale": self.rationale,
            "switched": self.switched,
            "preemption_active": self.preemption_active,
            "regime": self.regime,
        }


def assemble_observation(
    queues: Union[dict[str, float], Sequence[float]],
    active_phase: int = 0,
    elapsed_green: float = 0.0,
    queue_norm_scale: float = 20.0,
    green_norm_scale: float = 60.0,
) -> np.ndarray:
    """Build the canonical 6-element observation vector.

    [q_N/20, q_S/20, q_E/20, q_W/20, phase, green_elapsed/60]
    """
    if isinstance(queues, dict):
        # Accept "N"/"North"/"north"/"n" etc.: unknown spellings used to become 0
        by_dir = {"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}
        for key, val in queues.items():
            d = str(key).strip()[:1].upper()
            if d in by_dir:
                by_dir[d] += float(val)
        raw_q = [by_dir["N"], by_dir["S"], by_dir["E"], by_dir["W"]]
    else:
        raw_q = [float(q) for q in list(queues)[:4]]
        while len(raw_q) < 4:
            raw_q.append(0.0)

    q_arr = np.asarray(raw_q, dtype=np.float32)
    q_norm = np.clip(q_arr / float(queue_norm_scale), 0.0, 1.0)
    phase_val = np.float32(active_phase)
    elapsed_val = np.float32(min(1.0, max(0.0, elapsed_green / float(green_norm_scale))))

    return np.concatenate([q_norm, [phase_val, elapsed_val]]).astype(np.float32)


RICH_OBS_DIM = 12  # obs_mode="rich" in src/sumo/env.py
_LOG_SCALE = float(np.log1p(500.0))


def _logn(x) -> np.ndarray:
    return np.clip(np.log1p(np.maximum(np.asarray(x, dtype=np.float32), 0.0)) / _LOG_SCALE, 0.0, 1.0)


def _by_direction(values: Union[dict[str, float], Sequence[float], None]) -> list[float]:
    if values is None:
        return [0.0, 0.0, 0.0, 0.0]
    if isinstance(values, dict):
        by_dir = {"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}
        for key, val in values.items():
            d = str(key).strip()[:1].upper()
            if d in by_dir:
                by_dir[d] += float(val)
        return [by_dir["N"], by_dir["S"], by_dir["E"], by_dir["W"]]
    out = [float(v) for v in list(values)[:4]]
    return out + [0.0] * (4 - len(out))


def assemble_rich_observation(
    queues: Union[dict[str, float], Sequence[float]],
    active_phase: int = 0,
    elapsed_green: float = 0.0,
    counts: Union[dict[str, float], Sequence[float], None] = None,
    pending: float = 0.0,
    min_green: float = 10.0,
) -> np.ndarray:
    """12-feature observation, identical to TrafficSignalEnv(obs_mode="rich").

    [log q_N..q_W, log n_N..n_W, log pending, phase, green_elapsed/60, can_switch]
    with log x = log1p(x)/log1p(500). counts = all vehicles on the approach
    (moving too); when a live source only measures queues, the queue is used as
    a lower bound. pending = vehicles waiting to enter the network (0 for a camera).
    """
    q = _by_direction(queues)
    n = _by_direction(counts) if counts is not None else q
    n = [max(a, b) for a, b in zip(n, q)]  # a count can never be below the queue
    return np.concatenate([
        _logn(q), _logn(n),
        [float(_logn(pending)), float(active_phase), min(1.0, max(0.0, elapsed_green / 60.0)),
         float(elapsed_green >= min_green)],
    ]).astype(np.float32)


def basic_to_rich(obs6: np.ndarray, min_green: float = 10.0) -> np.ndarray:
    """Convert a 6-feature observation (queues/20, phase, elapsed/60) to the rich layout."""
    o = np.asarray(obs6, dtype=np.float32)
    elapsed = float(o[5]) * 60.0
    return assemble_rich_observation(o[:4] * 20.0, int(round(float(o[4]))), elapsed, min_green=min_green)


def default_ppo_model_path() -> Path:
    """Newest deployed policy: v2 (rich observation) if present, else v1."""
    v2 = config.MODELS_DIR / "ppo_traffic_v2.zip"
    return v2 if v2.exists() else config.PPO_MODEL.with_suffix(".zip")


class LivePPOController:
    """Real-time inference wrapper around trained Stable-Baselines3 PPO model.

    Works with both deployed policies: v1 (6 basic features) and v2 (12 rich,
    log-scaled features). obs_dim tells which one is loaded; predict() accepts a
    6-feature vector for either and converts it when the model is v2.
    """

    def __init__(
        self,
        model_path: Optional[Union[Path, str]] = None,
        deterministic: bool = True,
        device: str = "cpu",
    ) -> None:
        self.model_path = Path(model_path) if model_path else default_ppo_model_path()
        self.deterministic = deterministic
        self.device = device
        self.model = None
        self._load_model()

    def _load_model(self) -> None:
        if self.model_path.exists():
            try:
                from stable_baselines3 import PPO

                self.model = PPO.load(str(self.model_path), device=self.device)
                logger.info(f"Loaded PPO model from {self.model_path}")
            except Exception as exc:
                logger.warning(f"Failed to load PPO model from {self.model_path}: {exc}")
                self.model = None
        else:
            logger.warning(f"PPO weights not found at {self.model_path}")

    @property
    def is_available(self) -> bool:
        return self.model is not None

    @property
    def obs_dim(self) -> int:
        if self.model is None:
            return 6
        return int(self.model.observation_space.shape[0])

    @property
    def version(self) -> str:
        if self.model is None:
            return "none"
        return "v2 (12 rich features)" if self.obs_dim == RICH_OBS_DIM else "v1 (6 basic features)"

    def _fit_obs(self, obs: np.ndarray) -> np.ndarray:
        """Return obs in the layout the loaded model expects."""
        if obs.shape[0] == self.obs_dim:
            return obs
        if obs.shape[0] == 6 and self.obs_dim == RICH_OBS_DIM:
            return basic_to_rich(obs)
        raise ValueError(f"observation has {obs.shape[0]} features, model expects {self.obs_dim}")

    def predict(self, obs: np.ndarray) -> tuple[int, float, np.ndarray]:
        """Predict action, confidence, and class probabilities from 6D observation vector.

        Returns (action, confidence, probabilities)
        """
        obs = np.asarray(obs, dtype=np.float32)

        if self.model is None:
            if obs.shape[0] == RICH_OBS_DIM:  # the heuristic works on the 6-feature layout
                q = np.expm1(obs[:4] * _LOG_SCALE) / 20.0
                obs = np.concatenate([q, obs[9:11]]).astype(np.float32)
            # Fallback heuristic if weights missing
            # If cross-queue > active-queue, switch
            ns = obs[0] + obs[1]
            ew = obs[2] + obs[3]
            phase = int(obs[4])
            curr, other = (ns, ew) if phase == 0 else (ew, ns)
            act = 1 if other > (curr + 0.1) else 0
            probs = np.array([0.2, 0.8] if act == 1 else [0.8, 0.2], dtype=np.float32)
            return act, float(probs[act]), probs

        obs = self._fit_obs(obs)
        try:
            import torch

            obs_tensor = torch.as_tensor(obs, device=self.device).unsqueeze(0)
            with torch.no_grad():
                dist = self.model.policy.get_distribution(obs_tensor)
                probs = dist.distribution.probs.detach().cpu().numpy()[0]

            if self.deterministic:
                action = int(np.argmax(probs))
            else:
                action = int(self.model.predict(obs, deterministic=False)[0])

            confidence = float(probs[action])
            return action, confidence, probs
        except Exception as exc:
            logger.warning(f"Error during PPO predict: {exc}")
            action, _ = self.model.predict(obs, deterministic=self.deterministic)
            act = int(action)
            probs = np.array([0.5, 0.5], dtype=np.float32)
            probs[act] = 0.8
            probs[1 - act] = 0.2
            return act, float(probs[act]), probs


class LivePolicyActuator:
    """NEMA-compliant closed-loop signal actuator supporting multiple controllers."""

    def __init__(
        self,
        controller_type: str = "ppo",
        min_green: float = 10.0,
        max_green: float = 60.0,
        yellow_time: float = DEFAULT_YELLOW_S,
        all_red_time: float = DEFAULT_ALL_RED_S,
        fixed_green: float = 30.0,
        actuated_margin: float = 2.0,
        ppo_model_path: Optional[Union[Path, str]] = None,
        decision_interval_s: float = 5.0,
    ) -> None:
        """decision_interval_s: the PPO agent was trained to decide every 5 s of
        green (TrafficSignalEnv.delta_time); between decisions it holds, exactly as
        in training, instead of being queried on every live tick."""
        self.decision_interval_s = float(decision_interval_s)
        self._next_ppo_decision_at = self.decision_interval_s
        self._ppo_green_id = 0
        self.controller_type = controller_type.lower()
        self.min_green = min_green
        self.max_green = max_green
        self.yellow_time = yellow_time
        self.all_red_time = all_red_time
        self.fixed_green = fixed_green
        self.actuated_margin = actuated_margin

        # Controllers
        self.ppo = LivePPOController(model_path=ppo_model_path)

        # Emergency Preemption Coordinator
        self.preemption = PreemptionCoordinator(
            yellow_clearance_s=yellow_time,
            all_red_clearance_s=all_red_time,
            post_passage_hold_s=2.0,
            max_preempt_duration_s=45.0,
        )

        # State machine
        self.active_phase: int = 0  # 0: North-South, 1: East-West
        self.active_aspect: LiveSignalAspect = LiveSignalAspect.GREEN
        self.green_elapsed_s: float = 0.0
        self.time_in_state_s: float = 0.0

        # Operational metrics
        self.total_switches: int = 0
        self.last_decision: Optional[PolicyDecision] = None

    def request_preemption(self, req: PreemptionRequest) -> None:
        """Activate emergency priority green wave for an approaching emergency vehicle."""
        self.preemption.trigger_preemption(
            req, self.active_phase,
            current_aspect=self.active_aspect.name,
            aspect_elapsed_s=self.time_in_state_s,
        )

    def cancel_preemption(self) -> None:
        """Cancel any active emergency preemption."""
        self.preemption.cancel()

    def set_controller(self, controller_type: str) -> None:
        """Hot-swap controller mode ('ppo', 'actuated', 'fixed') without resetting signal state."""
        self.controller_type = controller_type.lower()

    def reset(self, phase: int = 0) -> None:
        """Reset signal actuator to initial green state."""
        self.active_phase = phase
        self.active_aspect = LiveSignalAspect.GREEN
        self.green_elapsed_s = 0.0
        self.time_in_state_s = 0.0
        self.total_switches = 0
        self.last_decision = None
        self._next_ppo_decision_at = self.decision_interval_s
        self._ppo_green_id = 0

    def _evaluate_policy_raw(self, obs: np.ndarray, raw_queues: np.ndarray,
                             rich_obs: Optional[np.ndarray] = None) -> tuple[int, float, np.ndarray, str, Optional[str]]:
        """Compute the unconstrained decision from the selected controller."""
        c_type = self.controller_type

        if c_type in ("fixed", "fixed-time"):
            raw_act = 1 if self.green_elapsed_s >= self.fixed_green else 0
            conf = 1.0
            probs = np.array([0.0, 1.0] if raw_act == 1 else [1.0, 0.0], dtype=np.float32)
            rat = (
                f"Fixed green expired ({self.green_elapsed_s:.1f}s >= {self.fixed_green:.1f}s) -> Requesting switch"
                if raw_act == 1
                else f"Fixed green holding ({self.green_elapsed_s:.1f}s < {self.fixed_green:.1f}s)"
            )
            return raw_act, conf, probs, rat, None

        if c_type in ("dual_regime", "dual-regime", "gating"):
            ns = float(raw_queues[0] + raw_queues[1])
            ew = float(raw_queues[2] + raw_queues[3])
            total_q = ns + ew

            # Oversaturated Gating Mode if severe backlog across intersection
            if total_q >= 25.0:
                regime_str = "Oversaturated (Anti-Spillback Gating)"
                bottleneck_is_ns = ns >= ew
                curr_is_bottleneck = (self.active_phase == 0 and bottleneck_is_ns) or (
                    self.active_phase == 1 and not bottleneck_is_ns
                )

                if curr_is_bottleneck:
                    if self.green_elapsed_s < self.max_green:
                        raw_act = 0
                        rat = f"GATING FLUSH: Bottleneck corridor ({'NS' if bottleneck_is_ns else 'EW'}) extended ({self.green_elapsed_s:.1f}s / {self.max_green:.1f}s)"
                    else:
                        raw_act = 1
                        rat = f"GATING FLUSH COMPLETE: Max green reached ({self.green_elapsed_s:.1f}s)"
                else:
                    # Secondary approach is metered: max green 15s to prevent downstream spillback
                    meter_limit = 15.0
                    if self.green_elapsed_s >= meter_limit:
                        raw_act = 1
                        rat = f"ANTI-SPILLBACK METERING: Secondary approach green capped at {meter_limit:.0f}s to prevent gridlock"
                    else:
                        raw_act = 0
                        rat = f"ANTI-SPILLBACK METERING: Metered green active ({self.green_elapsed_s:.1f}s / {meter_limit:.0f}s)"

                probs = np.array([0.05, 0.95] if raw_act == 1 else [0.95, 0.05], dtype=np.float32)
                return raw_act, 1.0, probs, rat, regime_str
            else:
                regime_str = "Undersaturated (Webster Delay-Minimization)"
                curr, other = (ns, ew) if self.active_phase == 0 else (ew, ns)
                if (other - curr) >= self.actuated_margin:
                    raw_act = 1
                    rat = f"Webster split: cross queue ({other:.1f} PCU) exceeds active ({curr:.1f} PCU) -> Requesting switch"
                elif self.green_elapsed_s >= 40.0:
                    raw_act = 1
                    rat = f"Webster cycle boundary ({self.green_elapsed_s:.1f}s >= 40.0s)"
                else:
                    raw_act = 0
                    rat = f"Webster flow holding green on active corridor ({curr:.1f} PCU)"
                probs = np.array([0.1, 0.9] if raw_act == 1 else [0.9, 0.1], dtype=np.float32)
                return raw_act, 1.0, probs, rat, regime_str

        if c_type in ("actuated", "rule-based"):
            ns = float(raw_queues[0] + raw_queues[1])
            ew = float(raw_queues[2] + raw_queues[3])
            curr, other = (ns, ew) if self.active_phase == 0 else (ew, ns)

            if (other - curr) >= self.actuated_margin:
                raw_act = 1
                rat = f"Cross queue exceeds active queue by {other - curr:.1f} PCU (margin={self.actuated_margin}) -> Requesting switch"
            elif self.green_elapsed_s >= self.max_green:
                raw_act = 1
                rat = f"Max green reached ({self.green_elapsed_s:.1f}s >= {self.max_green:.1f}s) -> Forcing switch"
            else:
                raw_act = 0
                rat = f"Active corridor dominant (Curr: {curr:.1f} vs Cross: {other:.1f} PCU) -> Holding green"

            probs = np.array([0.1, 0.9] if raw_act == 1 else [0.9, 0.1], dtype=np.float32)
            return raw_act, 1.0, probs, rat, None

        # Default: PPO Neural Agent, queried on the training decision grid only
        if self._ppo_green_id != self.total_switches:  # a new green started
            self._ppo_green_id = self.total_switches
            # training env: after a switch the agent next decides after 5 s of green
            self._next_ppo_decision_at = self.decision_interval_s
        if self.green_elapsed_s + 1e-9 < self._next_ppo_decision_at:
            wait = self._next_ppo_decision_at - self.green_elapsed_s
            probs = np.array([1.0, 0.0], dtype=np.float32)
            return 0, 1.0, probs, f"PPO holds between decisions (next decision in {wait:.1f}s)", None
        self._next_ppo_decision_at = self.green_elapsed_s + self.decision_interval_s
        use = rich_obs if (rich_obs is not None and self.ppo.obs_dim == RICH_OBS_DIM) else obs
        raw_act, conf, probs = self.ppo.predict(use)
        if raw_act == 1:
            rat = f"PPO Neural Policy predicts switch (confidence {conf*100:.1f}%) based on queue balance"
        else:
            rat = f"PPO Neural Policy predicts hold green (confidence {conf*100:.1f}%)"
        return raw_act, conf, probs, rat, None

    def step(
        self,
        queues: Union[dict[str, float], Sequence[float]],
        dt: float = 1.0,
        counts: Union[dict[str, float], Sequence[float], None] = None,
        pending: float = 0.0,
    ) -> PolicyDecision:
        """Advance the signal state machine by dt seconds and evaluate control policy.

        Enforces the ITE yellow (DEFAULT_YELLOW_S) and all-red (DEFAULT_ALL_RED_S) clearances
        and min/max green.
        """
        obs = assemble_observation(queues, self.active_phase, self.green_elapsed_s)
        raw_q = np.array([
            obs[0] * 20.0,
            obs[1] * 20.0,
            obs[2] * 20.0,
            obs[3] * 20.0,
        ], dtype=np.float32)

        self.time_in_state_s += dt
        switched = False

        # Emergency Preemption Priority Override
        if self.preemption.state != PreemptionState.IDLE:
            preempt_state, override_phase, p_msg = self.preemption.step(dt=dt)

            if preempt_state == PreemptionState.CLEARING:
                # the coordinator owns the clearance timing (full ITE yellow, then all-red)
                if self.preemption.clearing_aspect == "YELLOW":
                    self.active_aspect = LiveSignalAspect.YELLOW
                else:
                    self.active_aspect = LiveSignalAspect.ALL_RED

                decision = PolicyDecision(
                    action=1,
                    raw_action=1,
                    policy_name="PREEMPTION",
                    active_phase=self.active_phase,
                    active_aspect=self.active_aspect,
                    green_elapsed_s=self.green_elapsed_s,
                    time_in_state_s=self.time_in_state_s,
                    observation=obs,
                    probabilities=np.array([0.0, 1.0], dtype=np.float32),
                    confidence=1.0,
                    rationale=p_msg,
                    switched=False,
                    preemption_active=True,
                    regime=None,
                )
                self.last_decision = decision
                return decision

            elif preempt_state == PreemptionState.PREEMPTING and override_phase is not None:
                # a green after a clearance is a NEW green even on the same phase
                switched = (self.active_phase != override_phase
                            or self.active_aspect != LiveSignalAspect.GREEN)
                self.active_phase = override_phase
                self.active_aspect = LiveSignalAspect.GREEN
                if switched:
                    self.green_elapsed_s = 0.0
                    self.total_switches += 1
                else:
                    self.green_elapsed_s += dt

                decision = PolicyDecision(
                    action=0,
                    raw_action=0,
                    policy_name="PREEMPTION",
                    active_phase=self.active_phase,
                    active_aspect=self.active_aspect,
                    green_elapsed_s=self.green_elapsed_s,
                    time_in_state_s=self.time_in_state_s,
                    observation=obs,
                    probabilities=np.array([1.0, 0.0], dtype=np.float32),
                    confidence=1.0,
                    rationale=p_msg,
                    switched=switched,
                    preemption_active=True,
                    regime=None,
                )
                self.last_decision = decision
                return decision

            elif preempt_state == PreemptionState.RECOVERING:
                decision = PolicyDecision(
                    action=0,
                    raw_action=0,
                    policy_name="PREEMPTION",
                    active_phase=self.active_phase,
                    active_aspect=self.active_aspect,
                    green_elapsed_s=self.green_elapsed_s,
                    time_in_state_s=self.time_in_state_s,
                    observation=obs,
                    probabilities=np.array([1.0, 0.0], dtype=np.float32),
                    confidence=1.0,
                    rationale=p_msg,
                    switched=False,
                    preemption_active=True,
                    regime=None,
                )
                self.last_decision = decision
                return decision

        # State 1: In Yellow Clearance
        if self.active_aspect == LiveSignalAspect.YELLOW:
            if self.time_in_state_s >= self.yellow_time:
                # Yellow expired -> Transition to All-Red
                self.active_aspect = LiveSignalAspect.ALL_RED
                self.time_in_state_s = 0.0
                decision = PolicyDecision(
                    action=0,
                    raw_action=1,
                    policy_name=self.controller_type.upper(),
                    active_phase=self.active_phase,
                    active_aspect=self.active_aspect,
                    green_elapsed_s=self.green_elapsed_s,
                    time_in_state_s=self.time_in_state_s,
                    observation=obs,
                    probabilities=np.array([1.0, 0.0], dtype=np.float32),
                    confidence=1.0,
                    rationale=f"Yellow expired -> All-red clearance active ({self.all_red_time:.1f}s)",
                    switched=False,
                )
            else:
                decision = PolicyDecision(
                    action=0,
                    raw_action=1,
                    policy_name=self.controller_type.upper(),
                    active_phase=self.active_phase,
                    active_aspect=self.active_aspect,
                    green_elapsed_s=self.green_elapsed_s,
                    time_in_state_s=self.time_in_state_s,
                    observation=obs,
                    probabilities=np.array([1.0, 0.0], dtype=np.float32),
                    confidence=1.0,
                    rationale=f"Yellow clearance active ({self.time_in_state_s:.1f}s / {self.yellow_time:.1f}s)",
                    switched=False,
                )
            self.last_decision = decision
            return decision

        # State 2: In All-Red Clearance
        if self.active_aspect == LiveSignalAspect.ALL_RED:
            if self.time_in_state_s >= self.all_red_time:
                # All-red expired -> Open new Green phase
                self.active_phase = 1 - self.active_phase
                self.active_aspect = LiveSignalAspect.GREEN
                self.green_elapsed_s = 0.0
                self.time_in_state_s = 0.0
                self.total_switches += 1
                switched = True
                new_phase_name = "North-South" if self.active_phase == 0 else "East-West"
                decision = PolicyDecision(
                    action=0,
                    raw_action=1,
                    policy_name=self.controller_type.upper(),
                    active_phase=self.active_phase,
                    active_aspect=self.active_aspect,
                    green_elapsed_s=self.green_elapsed_s,
                    time_in_state_s=self.time_in_state_s,
                    observation=obs,
                    probabilities=np.array([1.0, 0.0], dtype=np.float32),
                    confidence=1.0,
                    rationale=f"Clearance complete -> {new_phase_name} GREEN OPENED",
                    switched=switched,
                )
            else:
                decision = PolicyDecision(
                    action=0,
                    raw_action=1,
                    policy_name=self.controller_type.upper(),
                    active_phase=self.active_phase,
                    active_aspect=self.active_aspect,
                    green_elapsed_s=self.green_elapsed_s,
                    time_in_state_s=self.time_in_state_s,
                    observation=obs,
                    probabilities=np.array([1.0, 0.0], dtype=np.float32),
                    confidence=1.0,
                    rationale=f"All-red intersection clearance ({self.time_in_state_s:.1f}s / {self.all_red_time:.1f}s)",
                    switched=False,
                )
            self.last_decision = decision
            return decision

        # State 3: In Active Green Phase
        self.green_elapsed_s += dt
        rich = assemble_rich_observation(queues, self.active_phase, self.green_elapsed_s,
                                         counts=counts, pending=pending, min_green=self.min_green)
        raw_act, conf, probs, rationale, regime_val = self._evaluate_policy_raw(obs, raw_q, rich)

        # Enforce safety guardrails: Minimum Green & Maximum Green
        if raw_act == 1:
            if self.green_elapsed_s < self.min_green:
                # Suppress switch: minimum green not met
                action = 0
                rationale = (
                    f"Switch requested by {self.controller_type.upper()} but CLAMPED by Min-Green "
                    f"({self.green_elapsed_s:.1f}s < {self.min_green:.1f}s required)"
                )
            else:
                # Trigger Yellow transition!
                action = 1
                self.active_aspect = LiveSignalAspect.YELLOW
                self.time_in_state_s = 0.0
                rationale = f"{rationale} -> Initiating {self.yellow_time:.1f}s Yellow Clearance"
        else:
            # Policy says hold green, but check Max-Green clamp
            if self.green_elapsed_s >= self.max_green:
                action = 1
                self.active_aspect = LiveSignalAspect.YELLOW
                self.time_in_state_s = 0.0
                rationale = f"MAX-GREEN safety limit reached ({self.green_elapsed_s:.1f}s >= {self.max_green:.1f}s) -> Forcing Yellow Clearance"
            else:
                action = 0

        decision = PolicyDecision(
            action=action,
            raw_action=raw_act,
            policy_name=self.controller_type.upper(),
            active_phase=self.active_phase,
            active_aspect=self.active_aspect,
            green_elapsed_s=self.green_elapsed_s,
            time_in_state_s=self.time_in_state_s,
            observation=obs,
            probabilities=probs,
            confidence=conf,
            rationale=rationale,
            switched=switched,
            preemption_active=False,
            regime=regime_val,
        )
        self.last_decision = decision
        return decision

    def sync_to_traci(self, conn: Any, tls_id: str, states: dict[str, str]) -> None:
        """Transmit current phase and aspect state to SUMO traffic light."""
        if conn is None or not tls_id or not states:
            return

        aspect = self.active_aspect
        phase = self.active_phase

        if aspect == LiveSignalAspect.YELLOW:
            key = "ns_yellow" if phase == 0 else "ew_yellow"
        elif aspect == LiveSignalAspect.ALL_RED:
            # All red state is all 'r'
            key = None
            all_red = "r" * len(states.get("ns_green", "rrrrrrrr"))
            try:
                conn.trafficlight.setRedYellowGreenState(tls_id, all_red)
                return
            except Exception:
                pass
        else:
            key = "ns_green" if phase == 0 else "ew_green"

        if key and key in states:
            try:
                conn.trafficlight.setRedYellowGreenState(tls_id, states[key])
            except Exception as exc:
                logger.debug(f"Failed to apply TLS state to TraCI: {exc}")
