# Results Summary

## Detection accuracy (test split)

| Model | Classes | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|
| COCO zero-shot baseline | 4 | 0.727 | 0.549 |
| Fine-tuned (ours) | 7 | 0.944 | 0.782 |

### Like-for-like comparison (4 shared classes)

| Class | COCO AP@0.5 | Fine-tuned AP@0.5 | Gain |
|---|---|---|---|
| car | 0.657 | 0.932 | +0.275 |
| motorcycle | 0.660 | 0.902 | +0.242 |
| bus | 0.901 | 0.974 | +0.073 |
| truck | 0.689 | 0.915 | +0.226 |
| **mean (4 classes)** | **0.727** | **0.931** | **+0.204** |

mAP@0.5:0.95 on the same 4 classes: 0.549 -> 0.746 (+0.196). The headline 0.727 vs 0.944 compares 4 classes against 7; use this table for a fair delta.

### Per-class AP (fine-tuned)

| id | class | AP@0.5 | AP@0.5:0.95 |
|---|---|---|---|
| 0 | car | 0.932 | 0.777 |
| 1 | motorcycle | 0.902 | 0.579 |
| 2 | autorickshaw | 0.976 | 0.830 |
| 3 | van | 0.957 | 0.911 |
| 4 | tractor | 0.954 | 0.748 |
| 5 | bus | 0.974 | 0.862 |
| 6 | truck | 0.915 | 0.764 |

## Count accuracy (counting is what the analysis layer uses)

- Images: 805, ground-truth boxes: 1429, predicted: 1640
- **MAE**: 0.371 vehicles/image
- RMSE: 0.954
- Bias: +0.262
- Exact-count matches: 76.0%
- **R² (agreement with 1:1 line)**: 0.801  (Pearson r = 0.941)

## Ablation - does PCU weighting matter?

Window: 274s

| Quantity | Naive count | PCU-weighted |
|---|---|---|
| flow P1 (PCU/h) | 1639 | 1410 |
| flow P2 (PCU/h) | 761 | 1043 |
| cycle (s) | 46.1 | 47.9 |
| green P1 (s) | 26.1 | 23.0 |
| green P2 (s) | 12.1 | 17.0 |
| avg delay (s/veh) | 12.35 | 14.01 |

**Green-time difference on P1: 3.1 s** - PCU weighting changes the recommended plan.

Note: the delays above are Webster's analytical estimate, each computed on that plan's own assumed flows, so they are not comparable with each other. The SUMO experiment below measures both plans on the same traffic.

## PCU weighting tested in SUMO (same traffic, paired seeds)

Calibration (single-class queue discharge after 120 s red; median headway from 5th vehicle; instantInductionLoop at stop line; step 0.1 s):

| Class | Saturation headway (s) | Effective PCU in SUMO | Literature PCU |
|---|---|---|---|
| car | 1.70 | 1.00 | 1.0 |
| motorcycle | 1.46 | 0.86 | 0.5 |
| autorickshaw | 1.53 | 0.90 | 1.5 |
| bus | 3.10 | 1.82 | 3.5 |
| truck | 2.10 | 1.24 | 3.5 |

Measured saturation flow: 2118 veh/h/lane.

| Scenario | Plan | Cycle (s) | Greens P1/P2 (s) | Mean delay (s/veh) | vs naive | 95% CI of reduction (s) |
|---|---|---|---|---|---|---|
| mixed | naive | 40 | 13.6/18.4 | 16.2 | - | - |
| mixed | pcu_literature | 40 | 20.3/11.7 | 20.1 | -24.6% | [-5.7, -2.2] |
| mixed | pcu_calibrated | 40 | 15.6/16.4 | 16.2 | +0.0% | [-0.6, 0.6] |
| mixed_high | naive | 40 | 13.6/18.4 | 57.2 | - | - |
| mixed_high | pcu_literature | 40 | 20.3/11.7 | 150.3 | -163.0% | [-112.8, -73.6] |
| mixed_high | pcu_calibrated | 40 | 15.6/16.4 | 52.9 | +7.5% | [-5.7, 14.3] |
| homogeneous | naive | 40 | 17.7/14.3 | 14.6 | - | - |
| homogeneous | pcu_literature | 40 | 17.7/14.3 | 14.6 | +0.0% | [0.0, 0.0] |
| homogeneous | pcu_calibrated | 40 | 17.7/14.3 | 14.6 | +0.0% | [0.0, 0.0] |

Literature PCU factors over-weight heavy vehicles relative to SUMO's vehicle models and increase delay; factors calibrated from measured discharge headways do not. PCU weighting is only beneficial when the factors match local discharge behaviour.

## Signal optimization (synthetic 2-phase demo)

- Critical flow ratio Y: 0.645
- Optimized cycle: 47.9 s
- Fixed-time avg delay: 21.68 s/veh
- Webster avg delay: 14.01 s/veh
- **Delay reduction: 35.4%**

## Domain gap (external clip)

- External clip: external: subek-yolo/pakistan traffic (test split)
- Detection quality vs benchmark: Qualitative only: external labels have garbled class names, so no mAP. Confirms the model still detects vehicles on local footage; magnitude of the domain gap must be quantified with hand-labelled local data.

## Adaptive control: Fixed-Time vs Rule-Based vs PPO (SUMO)

**Normal demand**

| Controller | Avg queue | Mean delay (s/veh) | Finished | Unfinished |
|---|---|---|---|---|
| Fixed-Time | 70.63 | 240.9 | 935 | 630 |
| Rule-Based | 64.65 | 249.4 | 918 | 647 |
| PPO | 61.74 | 278.6 | 835 | 730 |
| PPO v2 | 85.18 | 242.0 | 922 | 643 |

**Stress demand**

| Controller | Avg queue | Mean delay (s/veh) | Finished | Unfinished |
|---|---|---|---|---|
| Fixed-Time | 40.44 | 235.7 | 751 | 481 |
| Rule-Based | 34.10 | 210.7 | 802 | 430 |
| PPO | 29.50 | 281.1 | 653 | 579 |
| PPO v2 | 45.27 | 221.5 | 785 | 447 |

- normal: Rule-Based vs Fixed-Time delay 240.9 -> 249.4 s/veh (-3.5% reduction; 95% CI of reduction [-10.7, -6.3] s, 10 paired seeds)
- normal: PPO vs Fixed-Time delay 240.9 -> 278.6 s/veh (-15.6% reduction; 95% CI of reduction [-39.8, -35.6] s, 10 paired seeds)
- normal: PPO v2 vs Fixed-Time delay 240.9 -> 242.0 s/veh (-0.4% reduction; 95% CI of reduction [-5.3, 3.2] s, 10 paired seeds)
- stress: Rule-Based vs Fixed-Time delay 235.7 -> 210.7 s/veh (+10.6% reduction; 95% CI of reduction [19.9, 30.0] s, 10 paired seeds)
- stress: PPO vs Fixed-Time delay 235.7 -> 281.1 s/veh (-19.3% reduction; 95% CI of reduction [-50.4, -40.5] s, 10 paired seeds)
- stress: PPO v2 vs Fixed-Time delay 235.7 -> 221.5 s/veh (+6.0% reduction; 95% CI of reduction [11.3, 17.0] s, 10 paired seeds)

Delay metric: SUMO tripinfo timeLoss + departDelay over all generated vehicles, incl. unfinished and never-inserted ones.

## Arterial green-wave coordination (SUMO, measured)

SUMO 3-junction arterial, paired seeds, Bernoulli arrivals. Common cycle 90 s, arterial green 33 s, offsets {'J1': 0.0, 'J2': 32.0, 'J3': 68.0}.

**design** (arterial 500 veh/h, v/c = 0.76, 10 seeds)

| Comparison | Metric | Baseline | Green wave | Reduction | 95% CI (abs) |
|---|---|---|---|---|---|
| simultaneous_SB | travel_time_s | 244.35 | 151.32 | +38.1% | [90.01, 96.06] |
| simultaneous_SB | stops_per_veh | 2.81 | 0.96 | +65.8% | [1.81, 1.88] |
| simultaneous_SB | time_loss_s | 142.67 | 49.64 | +65.2% | [90.01, 96.06] |
| simultaneous_NB | travel_time_s | 243.88 | 178.44 | +26.8% | [63.29, 67.60] |
| simultaneous_NB | stops_per_veh | 2.85 | 2.74 | +3.6% | [0.05, 0.16] |
| simultaneous_NB | time_loss_s | 142.21 | 76.77 | +46.0% | [63.28, 67.60] |
| random_SB | travel_time_s | 186.75 | 151.32 | +19.0% | [24.83, 46.03] |
| random_SB | stops_per_veh | 2.00 | 0.96 | +52.0% | [0.75, 1.34] |
| random_SB | time_loss_s | 85.06 | 49.64 | +41.6% | [24.83, 46.02] |
| random_NB | travel_time_s | 188.72 | 178.44 | +5.4% | [-5.34, 25.91] |
| random_NB | stops_per_veh | 2.20 | 2.74 | -25.0% | [-1.00, -0.10] |
| random_NB | time_loss_s | 87.06 | 76.77 | +11.8% | [-5.33, 25.91] |

**oversaturated** (arterial 1200 veh/h, v/c = 1.82, 10 seeds)

| Comparison | Metric | Baseline | Green wave | Reduction | 95% CI (abs) |
|---|---|---|---|---|---|
| simultaneous_SB | travel_time_s | 368.40 | 285.83 | +22.4% | [79.22, 85.93] |
| simultaneous_SB | stops_per_veh | 7.80 | 6.04 | +22.5% | [1.39, 2.12] |
| simultaneous_SB | time_loss_s | 266.64 | 184.03 | +31.0% | [79.23, 85.98] |
| simultaneous_NB | travel_time_s | 362.15 | 295.58 | +18.4% | [62.14, 71.01] |
| simultaneous_NB | stops_per_veh | 7.13 | 6.66 | +6.5% | [0.09, 0.84] |
| simultaneous_NB | time_loss_s | 260.46 | 193.90 | +25.6% | [62.11, 71.01] |
| random_SB | travel_time_s | 317.25 | 285.83 | +9.9% | [18.83, 44.02] |
| random_SB | stops_per_veh | 7.02 | 6.04 | +14.0% | [0.51, 1.45] |
| random_SB | time_loss_s | 215.45 | 184.03 | +14.6% | [18.78, 44.05] |
| random_NB | travel_time_s | 309.75 | 295.58 | +4.6% | [-2.00, 30.35] |
| random_NB | stops_per_veh | 6.59 | 6.66 | -1.1% | [-0.67, 0.52] |
| random_NB | time_loss_s | 208.08 | 193.90 | +6.8% | [-2.00, 30.36] |
