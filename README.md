# 🚦 Adaptive Traffic Signal Timing Optimizer

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.6%20%7C%20CUDA-ee4c2c.svg)](https://pytorch.org/)
[![Ultralytics YOLOv8](https://img.shields.io/badge/YOLOv8-Object%20Detection-00FFFF.svg)](https://docs.ultralytics.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.64-FF4B4B.svg)](https://streamlit.io/)
[![SUMO Simulation](https://img.shields.io/badge/SUMO-Micro--Simulation-brightgreen.svg)](https://eclipse.dev/sumo/)

> **An Intelligent Vision-Based Adaptive Traffic Signal Controller** combining fine-tuned **YOLOv8** multi-class vehicle detection, **ByteTrack** tracking, **Passenger Car Unit (PCU)** queue capacity estimation, **Webster’s optimal signal timing formulation**, and **SUMO micro-simulation**.

---

## 📌 Executive Summary

Traditional fixed-time traffic signals in developing and rapidly growing cities operate on rigid, pre-programmed timers that ignore real-time lane demand. This wastes green time on empty approaches while congested lanes queue over multiple cycles, leading to avoidable fuel waste, excess emissions, and commuter delay.

This project implements a **camera-only, vision-driven adaptive traffic signal timing system** that requires no inductive loops. It detects and tracks vehicle classes from video, weights them into **Passenger Car Units (PCU)**, computes cycle lengths and green splits with **Webster’s method**, and evaluates every controller in **SUMO** over paired random seeds with 95% confidence intervals.

Every number in this README is produced by a script in `scripts/` and collected in
[`reports/results_summary.json`](reports/results_summary.json) by `scripts/consolidate_results.py`.
Headline measured results:

- **Detection:** fine-tuned YOLOv8n reaches mAP@0.5 **0.931** vs **0.727** for COCO YOLOv8n on the same 4 shared classes (+0.204).
- **Counting:** per-image count MAE **0.37** vehicles, R² **0.801** (Pearson r 0.941) on 805 test images (class-agnostic NMS, confidence 0.25).
- **Arterial green wave (3 junctions):** −38.1% travel time and −65.8% stops vs simultaneous offsets at design demand (v/c 0.76), 10 paired seeds.
- **Reinforcement learning:** with full ITE clearance (4 s yellow + 2 s all-red) PPO v2 cuts delay vs Fixed-Time by 6.0% under unbalanced stress demand (significant, 10 paired seeds) and ties it under normal demand (+0.4%, not significant); the actuated controller is best under stress (−10.6%).
- **PCU weighting:** literature PCU factors *increase* delay in SUMO (−24.6% vs naive counting); factors calibrated from SUMO discharge headways are neutral. PCU weighting only helps when the factors match local discharge behaviour.

---

## 🏗️ System Architecture (The Three Layers)

```mermaid
flowchart TD
    subgraph L1["Layer 1: Perception & Tracking"]
        A["Input: MP4 Clip / YouTube Stream / Live Camera"] --> B["Fine-Tuned YOLOv8n Detector\n(7 Classes: Car, Bus, Truck, Bike, Rickshaw, Van, Tractor)"]
        B --> C["ByteTrack Multi-Object Tracker\n(Kalman Filter + IoU Association)"]
    end

    subgraph L2["Layer 2: Spatial & Capacity Queue Analysis"]
        C --> D["Interactive Lane ROI Polygons\n(Ray-Casting Point-in-Polygon)"]
        C --> K["IPM homography + constant-velocity\nKalman filter -> ground speed (km/h)"]
        D --> E["PCU Capacity Weighting\n(literature factors, configurable;\nSUMO-calibrated set available)"]
        E --> F["Arrival Flow Ratios (y = q / s)"]
    end

    subgraph L3["Layer 3: Optimization & Signal Adaptation"]
        F --> G["Webster's Optimal Cycle Formula\nCo = (1.5L + 5) / (1 - Y)"]
        G --> H["Proportional Green-Split Allocation\ng_i = (y_i / Y) * (Co - L)"]
        H --> I["Safety Guardrails & Clamps\n(MIN: 7s, MAX: 90s, Cycle: 40-120s,\nITE yellow 3.3s / all-red 1.9s)"]
        I --> J["Unified Streamlit Command Dashboard\n(Live Signal Light Visualizer + Delay Charts)"]
    end
```

---

## ✨ Key Features

- **🎥 Multi-Source Ingestion:** Process local video files (`.mp4`, `.avi`, `.mov`, `.mkv`), pre-loaded benchmark clips, or directly stream from public **YouTube video links** via automated `yt-dlp` stream clipping.
- **🚗 7-Class Fine-Tuned Vehicle Detector:** Custom-trained YOLOv8n detector recognizing local heterogeneous vehicle mixes (`car`, `motorcycle`, `autorickshaw`, `van`, `tractor`, `bus`, `truck`), mAP@0.5 **0.944** over the 7 classes.
- **🔍 ByteTrack De-Duplication:** Stable trajectory and ID assignment preventing vehicle double-counting across frame windows.
- **⚖️ PCU Capacity Weighting:** Buses and trucks take longer to discharge than motorcycles. Factors live in `src/config.py`; the literature values are **not verified against IRC:106-1990**, and `scripts/calibrate_sumo_pcu.py` measures effective PCUs from discharge headways.
- **🚸 ITE Clearance Intervals:** Yellow and all-red computed from the ITE kinematic formula (`src/decision/clearance.py`); emergency preemption never shortens yellow (MUTCD).
- **📏 Ground-Speed Estimation:** Pixel tracks are projected to metres with a homography and smoothed by a constant-velocity Kalman filter (`src/analysis/kalman.py`).
- **🛣️ Corridor Coordination:** Green-wave offsets θ = (d/v) mod C, Robertson platoon dispersion and progression bandwidth, validated in a 3-junction SUMO arterial.
- **⏱️ Webster Signal Optimization:** Green time allocation bounded by minimum green, lost time and maximum green.
- **🚦 Live Signal Light Visualizer:** Traffic light cards showing green/red state, allocated green seconds and phase share.
- **📉 Delay Modeling:** Webster (1958) uniform + overflow delay for quick plan comparison; all headline comparisons use measured SUMO delay instead.
- **🧪 SUMO Evaluation:** 10 paired seeds, Bernoulli arrivals, delay = tripinfo `timeLoss + departDelay` over all generated vehicles (including unfinished ones), 95% Student-t confidence intervals.

---

## 📊 Empirical Benchmarks & Results

### 1. Object Detection Performance (Held-out Test Split: 805 images, 1,429 objects)

| Class | AP@0.5 | AP@0.5:0.95 | Notes |
| :--- | :---: | :---: | :--- |
| **Car** | 0.932 | 0.777 | Dominant traffic class |
| **Motorcycle** | 0.902 | 0.579 | High-density two-wheeler |
| **Autorickshaw** | **0.976** | **0.830** | Local 3-wheeler class |
| **Van** | 0.957 | 0.911 | Light commercial |
| **Tractor** | 0.954 | 0.748 | Agricultural / slow transit |
| **Bus** | **0.974** | **0.862** | Heavy transit |
| **Truck** | 0.915 | 0.764 | Freight |
| **Overall Mean (7 classes)** | **0.944** | **0.782** | |

Fair comparison on the **4 classes both models share** (car, motorcycle, bus, truck), same test split:
COCO YOLOv8n mAP@0.5 **0.727** → fine-tuned **0.931** (+0.204); mAP@0.5:0.95 0.549 → 0.746 (+0.196).
(0.944 vs 0.727 is not a like-for-like delta: it compares 7 classes with 4.)

Count accuracy (the quantity the signal planner consumes): MAE **0.371** vehicles/image, RMSE 0.954,
R² **0.801**, Pearson r 0.941, exact-count match 76.0% (class-agnostic NMS, confidence 0.25; with per-class
NMS the same set gave MAE 0.395, R² 0.785, because a vehicle could be kept twice under two classes).

### 2. Does PCU weighting improve the plan? (SUMO, same traffic, 10 paired seeds)

`scripts/calibrate_sumo_pcu.py` measures each class's saturation headway in SUMO (single-class queue
released after a 120 s red, median headway from the 5th vehicle):

| Class | Headway (s) | Effective PCU in SUMO | Literature PCU (config) |
| :--- | :---: | :---: | :---: |
| Car | 1.70 | 1.00 | 1.0 |
| Motorcycle | 1.46 | 0.86 | 0.5 |
| Autorickshaw | 1.53 | 0.90 | 1.5 |
| Bus | 3.10 | 1.82 | 3.5 |
| Truck | 2.10 | 1.24 | 3.5 |

`scripts/pcu_sumo_experiment.py` builds three Webster plans and runs each on the same SUMO traffic:

| Scenario | Plan | Greens P1/P2 (s) | Mean delay (s/veh) | vs naive | 95% CI of reduction (s) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Mixed (heavy vehicles N-S, two-wheelers E-W) | naive count | 13.6 / 18.4 | 16.2 | – | – |
| | literature PCU | 20.3 / 11.7 | 20.1 | **−24.6%** | [−5.7, −2.2] |
| | SUMO-calibrated PCU | 15.6 / 16.4 | 16.2 | +0.0% | [−0.6, 0.6] |
| Same mix, 1.6× volume | naive count | 13.6 / 18.4 | 57.2 | – | – |
| | literature PCU | 20.3 / 11.7 | 150.3 | **−163.0%** | [−112.8, −73.6] |
| | SUMO-calibrated PCU | 15.6 / 16.4 | 52.9 | +7.5% | [−5.7, 14.3] |
| Cars only (control) | all three | 17.7 / 14.3 | 14.6 | 0.0% | identical plans |

**Finding:** literature PCU factors over-weight heavy vehicles relative to how they discharge in SUMO and
make delay worse. Calibrated factors are at least as good as naive counting. Before deployment the PCU
factors must be calibrated on local footage.

### 3. Arterial green wave (SUMO, 3 junctions, 10 paired seeds)

Common cycle 90 s, arterial green 33 s, offsets J1 0 s / J2 32 s / J3 68 s (θ = (d/v) mod C).

| Demand | Direction | Metric | Simultaneous offsets | Green wave | Reduction | 95% CI (abs) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Design (v/c 0.76) | SB (progressed) | travel time (s) | 244.4 | 151.3 | **−38.1%** | [90.0, 96.1] s |
| | SB | stops/veh | 2.81 | 0.96 | **−65.8%** | [1.81, 1.88] |
| | NB (opposite) | travel time (s) | 243.9 | 178.4 | −26.8% | [63.3, 67.6] s |
| Oversaturated (v/c 1.82) | SB | travel time (s) | 368.4 | 285.8 | −22.4% | [79.2, 85.9] s |

Against *random* offsets the NB direction makes 25% more stops: one-way progression trades off the
opposite direction (see `reports/corridor_results.json`).

### 4. Adaptive control: Fixed-Time vs Rule-Based vs PPO (SUMO)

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

---

## 📁 Repository Structure

```text
adaptive-traffic-signal-optimizer/
│
├── app/                                 # Streamlit Web Application
│   ├── streamlit_app.py                 # Application entry point & navigation
│   ├── components/                      # UI modules (cards, charts, video, ROI editor, state)
│   └── pages/                           # Studios 01-07 (analysis, signal plan, metrics, RL,
│                                        #   NEMA 8-phase, live CCTV, corridor coordination)
│
├── configs/                             # Configuration templates
│   ├── intersections/                   # Intersection geometry & fixed-time baselines (JSON)
│   └── rois/                            # Preset lane polygon coordinates (JSON)
│
├── src/                                 # Core Engineering Engine
│   ├── config.py                        # Central PCU factors, thresholds, and clamps
│   ├── analysis/                        # ROI, counting, PCU conversion, IPM, Kalman, kinematics
│   ├── data/                            # Dataset loaders & YouTube ingestion (yt-dlp)
│   ├── decision/                        # Webster, delay, actuator, NEMA dual ring, clearance, corridor
│   ├── inference/                       # End-to-end video analyzer & keyframe renderer
│   ├── models/                          # YOLOv8 detector & ByteTrack integration
│   ├── reports/                         # Audit PDF and document generators
│   ├── rl/                              # Reinforcement learning (PPO training, controllers, evaluation)
│   └── sumo/                            # SUMO TraCI environment & network builder
│
├── scripts/                             # CLI utilities: training, evaluation, SUMO experiments
├── reports/                             # results_summary.json/.md and experiment outputs
├── tests/                               # Automated unit & regression tests (pytest)
├── requirements.txt                     # Pinned project dependencies
└── README.md                            # Project documentation
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10, 3.11, or 3.12
- Git
- SUMO is installed by pip (`eclipse-sumo` in `requirements.txt`); no separate install needed.

### 2. Environment Setup

```powershell
# Clone the repository
git clone https://github.com/Zubairilyas1/adaptive-traffic-signal-optimizer.git
cd adaptive-traffic-signal-optimizer

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 3. Running the Streamlit Dashboard

```powershell
streamlit run app/streamlit_app.py
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser.

### 4. Reproducing the results

```powershell
python scripts/count_accuracy.py               # count MAE / R²
python scripts/calibrate_sumo_pcu.py           # SUMO discharge headways -> effective PCU
python scripts/pcu_sumo_experiment.py          # naive vs PCU plans in SUMO
python scripts/run_corridor_experiment.py      # green wave vs simultaneous / random offsets
python scripts/evaluate_controllers.py         # Fixed-Time vs Rule-Based vs PPO
python scripts/consolidate_results.py          # -> reports/results_summary.json / .md
```

---

## 🧪 Running Unit Tests

The test suite covers Webster formulas, PCU weighting, ITE clearance intervals, the actuated
controller's max-out and dilemma-zone rules, NEMA dual-ring barrier and preemption timing, Kalman
speed estimation, corridor offsets/bandwidth, the SUMO RL environment, and the audit report:

```powershell
pytest
```

---

## ⚖️ Traffic Engineering Constants & Safety Guardrails

| Parameter | Value | Standard / Justification |
| :--- | :---: | :--- |
| **Saturation Flow ($s$)** | $1900\text{ PCU/h/lane}$ | HCM base value (SUMO measured: 2118 veh/h/lane, straight lane) |
| **Lost Time ($L$)** | $4.0\text{ s / phase}$ | Start-up lost time plus clearance |
| **Yellow / all-red (through)** | $3.28\text{ s} / 1.88\text{ s}$ | ITE formula, 50 km/h, 20 m crossing (`src/decision/clearance.py`) |
| **Yellow / all-red (left turn)** | $3.0\text{ s} / 2.53\text{ s}$ | ITE formula, 30 km/h, 15 m path |
| **Minimum Green ($\text{MIN\_GREEN}$)** | $7.0\text{ s}$ | Driver reaction time and pedestrian safety clearance |
| **Maximum Green ($\text{MAX\_GREEN}$)** | $90.0\text{ s}$ | Prevents cross-street queue starvation during peak congestion |
| **Cycle Range** | $40\text{ s} - 120\text{ s}$ | Bounded to avoid excessive phase transition delays |

---

## 📜 License
This project is intended to be released under the MIT License (a `LICENSE` file has not been added yet).
