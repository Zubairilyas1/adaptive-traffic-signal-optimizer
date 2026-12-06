# Traffic Signal Timing Optimizer from Intersection Video

**Course:** AI2002 Artificial Intelligence - Semester Project (Fall 2026)
**Path:** A - Software-Based
**Campus / Section:** FAST-NUCES Islamabad
**Group Members:** Zubair (24i-3142), Tawassul (24i-3100), Samiullah (24i-3070)
**Instructor:** AI2002 Artificial Intelligence Faculty
**Submission Date:** 06 December 2026

---

## 1. Problem Statement

Many intersections in Islamabad and Rawalpindi operate on fixed-time signal cycles that are set once and never adapt to actual traffic. Green time is regularly spent on empty approaches while a different approach queues for several cycles. This wastes fuel, increases delay and emissions, and worsens congestion. The core problem is that the signal does not know how much traffic is actually waiting on each approach.

## 2. Real-World Justification

Modern adaptive signal control systems are accurate but expensive, because they rely on buried inductive-loop sensors and dedicated controllers. A camera-based system needs no road works: it can run on existing CCTV or a single phone on a pole. This makes adaptive control practical for intersections where installing loop sensors is not feasible.

The stakeholder is a traffic engineer or municipal traffic operator. The decision they need to make is: *what green-time split should this intersection run for the next cycle to minimise total delay?* A network of such intersections affects daily commuters, fuel consumption and air quality.

## 3. Selected Path

Path A (Software-Based). The project implements a machine-learning detection pipeline combined with a traffic-engineering optimisation, deployed as a Streamlit application. It is not a CRUD system or a rule-based program with an AI label: the core signal depends on a trained neural network whose predictions feed the analysis and decision layers.

## 4. Objectives

1. Detect and classify vehicles from intersection footage using a trained object detector.
2. Convert raw detections into capacity-aware demand using Passenger Car Units (PCU).
3. Compute an optimal signal timing plan with Webster's method.
4. Quantify the delay reduction against the existing fixed-time plan.
5. Provide an interactive application demonstrating the complete flow.

## 5. Methodology

The system combines computer vision, traffic micro-simulation and reinforcement
learning:

1. **Model** - a fine-tuned YOLO detector localises and classifies vehicles.
2. **Analysis** - geometric lane ROIs and tracking produce de-duplicated per-lane counts, which are PCU-weighted and summarised as per-approach queue and arrival demand.
3. **Simulation** - the measured demand drives a SUMO four-approach intersection via TraCI.
4. **Decision** - three controllers are compared: a pre-timed **Fixed-Time** plan, a **Rule-Based** (actuated) plan, and a **PPO reinforcement-learning** agent that allocates green time adaptively. A Webster-based optimizer is also provided as a classical rule-based baseline for the delay comparison.

The layers are separated so each can be tested independently.

## 6. Algorithm Description

**Detection.** A single-stage convolutional detector is fine-tuned by transfer learning from COCO-pretrained weights on a merged dataset of seven vehicle classes. Fine-tuning is appropriate because the source imagery differs from COCO and because three target classes (autorickshaw, van, tractor) do not exist in COCO at all.

**Tracking.** Multi-object tracking (ByteTrack) assigns a persistent ID to each vehicle so that a vehicle is counted once per lane rather than once per frame.

**Lane counting.** Each lane is a polygon region of interest. A vehicle is assigned to the lane containing its ground-contact point, with a hysteresis state machine to prevent double counting.

**PCU weighting.** Each class is multiplied by a Passenger Car Unit factor (motorcycle 0.5, car 1.0, autorickshaw/van 1.5, tractor 3.0, bus/truck 3.5). A bus occupies far more road capacity than a motorcycle, so a naive vehicle count mis-estimates saturation. These factors are literature estimates; Section 11.3 shows they must be calibrated to local discharge behaviour.

**Queue and arrival analysis.** Per-approach halting queues and arrival rates are measured over a time window; these are the traffic indicators that drive the simulation and the controllers.

**Simulation.** SUMO micro-simulation (controlled through TraCI) models a four-approach intersection with two signal phases (North-South and East-West).

**Control.**
- *Fixed-Time*: alternates phases on a constant green time.
- *Rule-Based (actuated)*: extends green while the current phase is busier, switching once the other approach's queue exceeds a margin, with minimum and maximum green constraints.
- *PPO*: the agent observes per-approach halting queues plus the current phase and elapsed green, and chooses to keep or switch the phase. The reward is the negative total queue (minimising queue minimises delay). Proximal Policy Optimization is used, trained on CPU.

**Webster (classical baseline).** For the delay-reduction study, Webster's method computes an optimal cycle and green split:

```
Co = (1.5 * L + 5) / (1 - Y)          cycle length
g_i = (y_i / Y) * (Co - L)            effective green per phase
```

where `Y` is the sum of critical flow ratios and `L` the total lost time; greens are clamped to practical limits.

## 7. System Architecture

![System pipeline](figures/pipeline.png)

## 8. Dataset Description

- **Source:** Roboflow Universe (public datasets), merged from three sources:
  `thesis-swpxf/traffic-surveillance-system` (Public Domain),
  `amit-3ttxd/indian-traffic-objects` (CC BY 4.0),
  `image-detection-kwo9b/surveillance-system-rnklm` (CC BY 4.0).
- **Size:** 8,513 images (train 6,746 / val 962 / test 805), 21,275 annotated boxes.
- **Classes (7):** car, motorcycle, autorickshaw, van, tractor, bus, truck.
- **Preprocessing:** auto-orient, resize to 640x640; labels converted to a unified class index.
- **Limitations:** class imbalance (bus and van are thin classes); the source footage is video-derived, so train/test splits likely share visually similar frames; the imagery is not from Pakistani roads.

## 9. Implementation Details

- **Framework:** PyTorch 2.6, Ultralytics YOLOv8, OpenCV, Streamlit.
- **Hardware:** local NVIDIA T1200 (4 GB) for inference; training on Kaggle's free GPU, because the local GPU thermally throttles and shuts the laptop down under sustained load.
- **Model:** YOLOv8n fine-tuned for 7 classes; ~34 FPS inference at 640 px.
- **Code structure:** `src/models`, `src/analysis`, `src/decision`, `src/inference`, `app/`, `scripts/`, `tests/`.

## 10. Testing

- **Unit tests (pytest):** ROI geometry, tracking de-duplication, PCU math, flow conversion, Webster, delay, ITE clearance intervals, the actuated controller (including a regression test that a dilemma-zone extension can never exceed max green), NEMA dual-ring barrier and preemption timing, Kalman ground-speed estimation, corridor offsets and bandwidth, the SUMO RL environment, and the audit report.
- **Formula validation:** Webster's cycle and green split and the delay formula are checked against hand-worked textbook examples.
- **Simulation experiments:** every controller and plan comparison runs in SUMO over 10 paired seeds with Bernoulli arrivals, and reports a 95% Student-t confidence interval on the paired difference.

## 11. Results

All numbers below are generated by scripts in `scripts/` and collected in `reports/results_summary.json`.

### 11.1 Detection accuracy (test split)

| Model | Classes | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|
| COCO zero-shot baseline | 4 | 0.727 | 0.549 |
| Fine-tuned (ours), same 4 classes | 4 | 0.931 | 0.746 |
| Fine-tuned (ours), all classes | 7 | 0.944 | 0.782 |

On the four classes both models share, fine-tuning lifts mAP@0.5 by +0.204 (0.727 → 0.931). The model also adds three classes COCO cannot detect (autorickshaw, van, tractor).

![Training curves](kaggle_training/results.png)

![Confusion matrix](eval_finetuned/confusion_matrix_normalized.png)

### 11.2 Count accuracy

Counting is what the analysis layer actually consumes, so detection mAP alone is insufficient.

- MAE 0.371 vehicles/image, RMSE 0.954, bias +0.262, exact-count matches 76.0% (805 images).
- R² 0.801 against the 1:1 line (Pearson r 0.941).
- Measured with class-agnostic NMS at confidence 0.25. Per-class NMS gave MAE 0.395 and R² 0.785: a vehicle could be
  kept twice under two classes (e.g. "bus" and "truck" on the same box).

![Count accuracy](figures/count_accuracy.png)

### 11.3 Does PCU weighting help? (SUMO)

An earlier ablation scored each plan with Webster's delay formula on that plan's own assumed flows, so its delays were not comparable. The SUMO experiment instead runs both plans on the same traffic.

**Calibration.** `scripts/calibrate_sumo_pcu.py` releases a single-class queue after a 120 s red and takes the median headway from the 5th vehicle onwards:

| Class | Headway (s) | Effective PCU in SUMO | Literature PCU |
|---|---|---|---|
| car | 1.70 | 1.00 | 1.0 |
| motorcycle | 1.46 | 0.86 | 0.5 |
| autorickshaw | 1.53 | 0.90 | 1.5 |
| bus | 3.10 | 1.82 | 3.5 |
| truck | 2.10 | 1.24 | 3.5 |

**Experiment.** `scripts/pcu_sumo_experiment.py` compares three Webster plans on mixed traffic (buses and trucks north-south, two-wheelers east-west), using 10 paired seeds:

| Scenario | Plan | Greens P1/P2 (s) | Mean delay (s/veh) | vs naive | 95% CI of reduction (s) |
|---|---|---|---|---|---|
| mixed | naive count | 13.6 / 18.4 | 16.2 | – | – |
| mixed | literature PCU | 20.3 / 11.7 | 20.1 | −24.6% | [−5.7, −2.2] |
| mixed | calibrated PCU | 15.6 / 16.4 | 16.2 | +0.0% | [−0.6, 0.6] |
| mixed ×1.6 | naive count | 13.6 / 18.4 | 57.2 | – | – |
| mixed ×1.6 | literature PCU | 20.3 / 11.7 | 150.3 | −163.0% | [−112.8, −73.6] |
| mixed ×1.6 | calibrated PCU | 15.6 / 16.4 | 52.9 | +7.5% | [−5.7, 14.3] |
| cars only (control) | all | 17.7 / 14.3 | 14.6 | 0.0% | identical plans |

**Finding.** Literature PCU factors weight heavy vehicles about twice as much as they actually discharge in SUMO, so they starve the two-wheeler approach and increase delay. Factors calibrated from measured headways are at least as good as naive counting. PCU weighting is therefore only as good as its calibration, and the factors must be measured on local footage before deployment.

### 11.4 Arterial green-wave coordination (SUMO)

Setup: a 3-junction arterial with a common cycle of 90 s, arterial green 33 s, and offsets θ = (d/v) mod C (0 / 32 / 68 s). It was run over 10 paired seeds.

| Demand | Direction | Metric | Simultaneous | Green wave | Reduction | 95% CI (abs) |
|---|---|---|---|---|---|---|
| design, v/c 0.76 | SB (progressed) | travel time (s) | 244.4 | 151.3 | −38.1% | [90.0, 96.1] |
| design | SB | stops/veh | 2.81 | 0.96 | −65.8% | [1.81, 1.88] |
| design | NB (opposite) | travel time (s) | 243.9 | 178.4 | −26.8% | [63.3, 67.6] |
| oversaturated, v/c 1.82 | SB | travel time (s) | 368.4 | 285.8 | −22.4% | [79.2, 85.9] |

Against random offsets, the opposite (NB) direction makes 25% more stops. One-way progression is a trade-off.

### 11.5 Domain gap

On external Pakistani footage (300-image public set), the model averaged 2.53 detections/image and identified all seven classes, including autorickshaw. The external labels are not usable for mAP, so this only confirms qualitatively that the model still detects vehicles on local footage.

![Domain gap](figures/domain_gap.png)

### 11.6 Adaptive control: Fixed-Time vs Rule-Based vs PPO

Single SUMO intersection, 10 paired test seeds (42-51) with Bernoulli arrivals. Delay = SUMO tripinfo
`timeLoss + departDelay` over **all** generated vehicles, including unfinished ones and ones never
inserted, so a controller cannot look better by keeping traffic out of the network.

| Controller | Normal demand delay (s/veh) | vs Fixed-Time | Stress demand delay (s/veh) | vs Fixed-Time |
| :--- | :---: | :---: | :---: | :---: |
| Fixed-Time (30 s greens) | 240.9 | – | 235.7 | – |
| Rule-Based (actuated) | 249.4 | +3.5% (worse) | 210.7 | **−10.6%** |
| PPO v1 (queue reward, single seed) | 278.6 | +15.6% (worse) | 281.1 | +19.3% (worse) |
| **PPO v2 (retrained)** | **242.0** | **+0.4% (n.s.)** | **221.5** | **−6.0%** |

95% CIs of the paired delay reduction for PPO v2: [−5.3, 3.2] s (normal, includes 0: no significant
difference) and [11.3, 17.0] s (stress, significant). Rule-Based control is best under the highly unbalanced
stress demand; under normal demand no controller beats Fixed-Time significantly.

Every phase change in the environment runs the ITE clearance: 4 s yellow and 2 s all-red (3.28 s and
1.88 s rounded up to whole simulation seconds). Earlier versions of this table came from an environment with a
3 s yellow and no all-red; switching was cheaper there, so all delays were lower and PPO v2 looked better
(−4.5% / −7.4%). After adding the all-red the agent was retrained (`runs/ppo_v3`, 200k steps), but on the
validation seeds neither new checkpoint beat the existing v2 policy, so v2 was kept
(`reports/figures/ppo_selection.json`).

**What changed between PPO v1 and v2:**
- v1 was trained on one fixed seed and demand, so it memorised one trajectory; its observation clipped at 20 vehicles.
- v2 is trained on the integrand of the evaluation metric (vehicle-seconds of delay per step), with domain-randomised
  demand and seeds, a 12-feature log-scaled observation (queues, vehicle counts, insertion backlog, phase, can-switch
  flag), γ = 0.99 and reward normalisation.
- The checkpoint was selected on separate validation seeds (1000-1009), so the test seeds were never used for training
  or selection.
- An earlier v2 attempt with clipped observations did not learn (value-function explained variance ≈ 0).

**Earlier evaluator bugs that were fixed:**
- Throughput was sampled once per 5 s step.
- Delay was computed as waiting time ÷ arrivals.
- Vehicles never inserted were missing from tripinfo.
- Evaluation runs shared the `sim/` folder with other SUMO processes.

The old "57.6% / 79.4%" PPO figures came from the biased evaluator and are withdrawn.

![Controller comparison](figures/rl_comparison.png)

## 12. Limitations

- **Dataset imbalance:** bus and van are thin classes; per-class metrics are reported rather than overall accuracy.
- **Near-duplicate frames:** video-derived source data likely leaks visually similar frames across splits, so the 0.944 mAP is optimistic.
- **Domain gap:** training data is not from Pakistani roads. The external run is qualitative because its labels are unusable; the size of the gap must be measured with hand-labelled local footage.
- **PCU factors** in `src/config.py` are literature estimates, NOT VERIFIED against IRC:106-1990. The SUMO calibration shows they over-weight heavy vehicles for SUMO's vehicle models. Real factors must be measured on site.
- **Homography:** Studio 01 has a calibration panel (four surveyed road points forming a measured rectangle). Without it a heuristic default is used, and calibrated speed accuracy on real footage has not been measured against radar or GPS.
- **Lane ROIs** are drawn manually; lane assignment is geometric, not learned.
- **Webster's method** is only valid under undersaturated conditions; the code flags oversaturation rather than returning a misleading plan.
- **Simulation only:** all controller results are from SUMO; none have been field-tested.
- The system is an **assistive prototype**, not a certified signal controller.

## 13. Conclusion and Future Work

The project delivers an end-to-end adaptive signal system:
- A fine-tuned detector and tracker measure per-approach demand.
- Webster planning, ITE clearance intervals, an actuated controller and a NEMA dual ring turn that demand into safe signal timing.
- Every claim is checked in SUMO with paired seeds and confidence intervals.

Two results matter most. First, green-wave coordination cuts arterial travel time by 38% at design demand. Second, PCU weighting only helps when its factors are calibrated: literature values made delay worse.

Reinforcement learning needed care. The first PPO agent was worse than fixed-time control once it was
measured with an unbiased delay metric. Retrained on the metric's own integrand, with domain randomisation and
validation-based model selection, PPO v2 reduces delay against Fixed-Time by 6.0% under unbalanced stress
demand (significant over 10 paired seeds) and ties it under normal demand (+0.4%, not significant), once every
phase change pays the full ITE yellow and all-red. A simple actuated controller is still better under stress
(−10.6%). That honest comparison is itself a result: learned control can help, but it is not automatically
better than good engineering, and its advantage shrinks when switching costs are modelled correctly.

Future work:
- Hand-labelled local data to quantify the domain gap.
- Calibrated local PCU factors.
- Adding the ITE all-red interval to the SUMO training environment.
- Coupling measured CV demand into live RL control.
- Edge deployment using the exported ONNX model.


---

## References

1. Webster, F. V. (1958). *Traffic Signal Settings*. Road Research Technical Paper No. 39, HMSO, London.
2. Jocher, G. et al. (2023). *Ultralytics YOLOv8*.
3. Zhang, Y. et al. (2022). *ByteTrack: Multi-Object Tracking by Associating Every Detection Box*.
4. Schulman, J. et al. (2017). *Proximal Policy Optimization Algorithms*. arXiv:1707.06347.
5. Lopez, P. A. et al. (2018). *Microscopic Traffic Simulation using SUMO*. IEEE ITSC.
6. Raffin, A. et al. (2021). *Stable-Baselines3: Reliable Reinforcement Learning Implementations*. JMLR.
7. Roboflow Universe datasets (see Section 8 for sources and licences).
