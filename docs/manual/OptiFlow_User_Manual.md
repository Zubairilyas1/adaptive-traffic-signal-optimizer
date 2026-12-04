# OptiFlow: User Manual and Test Report

**Analysing a real YouTube traffic video, step by step, and how every part works**

*Prepared 4 December 2026. Every screenshot in this manual was taken from the running app (Streamlit 1.64, CPU
only) while it processed the videos below. Nothing was staged or edited.*

## How to read this manual

| Part | What it gives you |
|---|---|
| **A. Walkthrough** | You upload a YouTube video and follow it through every screen. After each step, a box **"Behind the scenes"** explains what the code does at that moment and points to the concept in Part B. |
| **B. How it works** | Every concept used: YOLO, ByteTrack and its 8-state Kalman filter, lane ROIs, hysteresis, PCU, the 4-point DLT homography, the ground Kalman filter, Webster, the delay model, ITE clearance, NEMA dual ring, fail-safe, preemption, SUMO, PPO, the corridor green wave and the statistics. Each one has its formula, the real parameter values from the code, a worked example, and its limits. |
| **C. Test report** | What was tested, what worked, the bugs that the test exposed (and that were fixed), the measurements, and what is still open. |

## The videos used

Both videos are published on YouTube under the **Creative Commons Attribution (CC BY)** licence (reuse allowed with
credit).

| Video | Source | Used for |
|---|---|---|
| *"4K Road traffic video for object detection and tracking – free download now!"* by **Karol Majek** | youtube.com/watch?v=MNn9qKG2UFI (CC BY) | Main walkthrough. A fixed, elevated camera over a dual carriageway. A 60 s cut (1:00 to 2:00) at 1280x720, 30 fps, 1,800 frames: `data/youtube/road_majek_60s.mp4`. |
| *"Monitoring CCTV Street Traffic"* (channel "MotoGp Crash") | youtube.com/watch?v=9iz9N4aKgrU (CC BY) | Tests the app's own **YouTube URL** ingest mode. It is a telephoto street view with buses, trams and heavy occlusion. |

The road video was cut from the copy already in the project (`data/samples/test_mnn3.webm`), because YouTube refused a
fresh download of it with HTTP 403 on the test day (see step A14).

---

# Part A. Walkthrough

## A0. Start the app

```
cd "D:\5th Semester\2.AI\Project"
.venv\Scripts\python.exe -m streamlit run app\streamlit_app.py
```

The browser opens at `http://localhost:8501`. The sidebar lists the studios in the order you use them:

- **Phase 1:** perception (01 to 03).
- **Phase 2:** signal optimisation (04 to 06).
- **Phase 3:** the arterial corridor (07).

## A1. Operations Hub

![Operations Hub](img/01_hub.png)

The hub summarises the project. Each KPI card is read from `reports/results_summary.json`:

- the 7-class detector, and its +0.204 mAP@0.5 gain over COCO on the 4 classes both models share;
- the ITE clearance times (3.28 s yellow, 1.88 s all-red);
- the three timing regimes;
- the measured corridor result (−38 % travel time).

The interactive simulator in the middle is a teaching aid that runs in your browser (JavaScript). It is not connected
to the Python pipeline.

> **Behind the scenes.** `app/streamlit_app.py` builds the navigation with `st.navigation`. The KPIs come from
> `src/reports/verified_results.py`, the single source for every number shown in the app and the reports. The
> studios live in `app/studios/`. That folder used to be called `app/pages/`, which made Streamlit fall back to its
> old page system for the first visitor after each start; see Part C.

## A2. Open Studio 01 (Video Analysis)

![Studio 01 at start](img/02_studio01_start.png)

The page has two columns:

- **1. Topology & Geometry** (left). You choose the intersection type and draw the lanes.
- **2. Video Feed Ingestion** (right). You choose where the video comes from.

The header chips state the configuration honestly: fine-tuned detector, a 2.5 s fail-safe watchdog, an SQLite log,
and a **virtual** controller bridge, because no real signal hardware is attached.

## A3. Step 1: tell the app where the lanes are (lane ROIs)

The counter needs to know which pixels belong to which lane. For this road I drew three lanes on a frame of the video:

- **A1, A2:** the two lanes coming *towards* the camera. Approach A.
- **B1:** the lane going *away*. Approach B.

I saved them as `data/youtube/road_majek_rois.json` and loaded the file under **Load a custom ROI JSON**.

![Lane table after loading the JSON](img/03_roi_table.png)

The table now shows the uploaded lanes. Each lane is a 4-corner polygon in frame pixels. You can also edit the
numbers directly in the table.

To check the polygons, I uploaded a still frame of the video as the **Background image**:

![ROI preview](img/04_roi_preview.png)

> **Behind the scenes** (Part B §4–5).
> - A vehicle belongs to a lane when the **bottom-centre of its box** lies inside the polygon. That point is where the
>   tyres touch the road; the box centre would be at roof height and land in the wrong lane for tall vehicles.
> - The test is the classic *ray-casting* point-in-polygon test, run against a polygon shrunk by 3 px to stop
>   flicker on shared lane edges.
> - A JSON records the resolution it was drawn at (`frame_width`, `frame_height`). If the video differs,
>   `fit_rois_to_frame` scales the polygons.
>
> **Bug found here and fixed:** the uploaded JSON *was* used, but the app kept the **preset's** path. So these
> 1280x720 lanes were rescaled as if they had been drawn at 768x432 (×1.67), and the table kept showing the preset.

## A4. Step 2: upload the video

Choose **Ingest Mode → Upload Local Video** and drop the MP4 file:

![Video uploaded](img/05_video_uploaded.png)

The other ingest modes are: a bundled sample clip, a laptop/USB camera, a phone or IP camera (RTSP), a
**YouTube URL** (step A14), and a synthetic scenario. **Sampling stride** processes every N-th frame. Stride 1 is the
most accurate; above 2 the tracker starts losing short tracks, and the app warns about this.

> **Behind the scenes.** The upload is written to the app's temp folder. Its frame rate is read with OpenCV
> (`CAP_PROP_FPS`, here 30). Duration is computed as `(last frame index + 1) / fps` = 1800 / 30 = 60.0 s, and is
> later used to turn counts into hourly flows.
>
> **Bug found here and fixed:** for uploaded videos the calibration panel (next step) never appeared. It was only
> offered for the bundled clips, so uploaded footage always used the uncalibrated ground plane.

## A5. Step 3: calibrate the ground plane (the 4-point DLT)

The camera sees the road in perspective: one pixel near the top of the image covers far more road than one pixel at
the bottom. To measure speeds in km/h and queues in metres, the app needs the mapping from image pixels to metres on
the road. That mapping is a **homography**, and it is fixed by **4 points**.

Open **Camera ground-plane calibration**, choose **Surveyed 4-point calibration**, and enter:

- **Rectangle width = 7.0 m.** The inbound carriageway, two lanes of 3.5 m. *Assumed* standard lane width.
- **Stop line to far edge = 35.4 m.** Derived below.

Then click the four corners on the frame. Choose a corner name with the radio buttons, then click the image:

![Calibration panel](img/06_calibration_panel.png)

![Four points placed](img/07_calibration_points.png)

**Where 35.4 m comes from, and how I checked the points.** I placed the four corners at the kerb and the median at
image rows 250 and 560. Then I computed the homography and projected the **centre-line dashes** onto the ground:

- If the four points form a true rectangle, consecutive dashes must land at equal spacing, and on the lane line
  (x = 3.5 m).
- They landed at x = 3.3–3.8 m. Their spacings agreed to **±11 %** (the points are hand-picked and the road curves
  slightly).
- Taking the Polish standard dash pattern P-1a (4 m line + 8 m gap = 12 m period, again an *assumption*), the
  rectangle is 2.9 periods long, which gives **35.4 m**.

The app then shows two checks:

![Calibration preview and bird's-eye view](img/08_calibration_preview.png)

- **Left:** 5 m distance lines projected back onto the camera image.
- **Right:** the **bird's-eye view**, the road re-drawn from above using the inverse mapping. Lane lines should come out
  straight and parallel, and cars should keep a constant size along the road.

Press **Save calibration for this source**. It is stored in `data/calibrations/` and reloaded the next time you open
the same video.

> **Behind the scenes** (Part B §7). A point (u, v) is written as (u, v, 1), multiplied by a 3x3 matrix H, and divided
> by the third component. That division is what creates perspective. H has 9 numbers but only 8 matter (scaling H
> changes nothing), and each point pair gives 2 equations, so **4 points give the 8 equations**. That is the 4-point
> *Direct Linear Transform*; the app solves it with `cv2.getPerspectiveTransform`
> (`IPMTransformer.from_survey`, `src/analysis/ipm.py`). It rejects point orders that cross over (a "bow-tie"). It
> clips anything beyond 10 % past the far edge, because near the horizon one pixel can span more than half a metre and
> once produced 400 km/h.
>
> **Bug found here and fixed:** the click picker placed the points in the wrong place, by up to 160 px:
> - Streamlit shrank the chart's plot area to about 197 px wide while still drawing the 640-px image over it, so
>   picture and click grid did not line up.
> - Its theme also took 20 px off the height.
>
> After the fix, a test clicking four known pixels got all four back within the 6-px click grid.

## A6. Step 4: run the analysis

Press **Execute Video Analysis & Generate Plan**. A progress bar follows the frames:

![Running](img/10_running.png)

On this laptop's CPU the 1,800 frames took about **62 s**, roughly 29 frames per second.

> **Behind the scenes: what happens to every frame** (`src/inference/analyze_video.py`).
> 1. **Decode** the frame (OpenCV / FFmpeg).
> 2. **Detect** vehicles with the fine-tuned **YOLOv8n**, 7 classes: car, motorcycle, autorickshaw, van, tractor, bus,
>    truck (§2).
>    - Confidence threshold 0.10, NMS IoU 0.45.
>    - NMS is now **class-agnostic**: one box per vehicle whatever its class. See C3.
> 3. **Track** with **ByteTrack** (§3). Each track has an **8-number Kalman state**: box centre x, y, aspect ratio,
>    height, and the velocity of each. Each frame it predicts where every box should be, then matches predictions to
>    new boxes by overlap (IoU), in two rounds:
>    - first with confident boxes;
>    - then with weak ones (0.1–0.25), to keep half-hidden cars tracked.
>
>    The tracker is reset before every video. This was a bug: a new video inherited the old video's tracks (C3).
> 4. **Assign to a lane:** the bottom-centre point is tested against the lane polygons, with **hysteresis**: a track
>    must stay in a lane for 3 observations or 0.2 s before it is confirmed (§5).
> 5. **Count each track once**, on its first confirmed lane. Its **class is decided by a vote over the whole track,
>    weighted by box area**. This is new; see C3.
> 6. **Convert to PCU** (passenger car units): car 1.0, motorcycle 0.5, bus and truck 3.5, and so on (§6).
> 7. **Project to the ground** with the homography from step 3. A second, per-vehicle **Kalman filter** in metres
>    turns positions into a smooth speed. A speed below the halted threshold marks the vehicle as *queued*; above it,
>    as *flowing* (§8).
> 8. **Run the actuated signal controller** on the measured queues: minimum green, gap-out, max-out from the first
>    conflicting call, and phase skipping (§9).
> 9. **Draw the HUD** onto a copy of the frame and write the annotated MP4 (H.264).
>
> At the end the session is written to the SQLite telemetry database.

## A7. Step 5: read the results

![Result KPIs](img/11_results_kpis.png)

| KPI | Value | Meaning |
|---|---|---|
| Total vehicles | **64** | Unique vehicle tracks counted in the lanes (approach A 46, B 18). |
| PCU demand | **78.0** | A: 38 cars + 5 trucks + 1 bus + 2 motorcycles = 38 + 17.5 + 3.5 + 1.0 = 60.0. B: 18 cars = 18.0. |
| Max queue | **0.0 m** | Correct: this road has no signal, so traffic never stops. |
| Empty green avoided | **0.0 s** | No gap-out happened, because traffic never paused (see the actuation log). |

![Annotated video and queue timeline](img/12_results_video_and_timeline.png)

The **annotated video** shows:

- every tracked box, with its ID, class and confidence;
- the lane polygons;
- the controller's current phase and decision ("Resting in green on A: zero conflicting demand");
- a 3-aspect signal head for each approach.

The **queue timeline** stays near zero because the traffic flows freely.

![3D queue view](img/13_queue_3d.png)

The **3D queue view** draws one column per approach. Its height is the queue in metres and its colour the waiting
PCU; both are zero here.

The result tabs:

![Spatial queue tab](img/14_tab_spatial.png)

**Spatial Queue & Backlog.**

- Per approach: vehicles, PCU, halted vs flowing PCU, and the physical queue in metres.
- A chart by class.
- A chart of PCU per lane: A1 and A2 split the inbound traffic, B1 carries the outbound traffic.

![Actuation log](img/15_tab_secondbysecond.png)

**Second-by-Second Actuation Log.** Every phase change with its reason (gap-out, max-out, skip). Here there is none:
vehicles kept arriving on A, so its green kept being extended, and the 90 s max green (counted from the first
conflicting call) was not reached within 60 s.

![Dual-regime signal plan](img/16_tab_dualregime.png)

**Dual-Regime Signal Plan.** The optimised plan for these counts (explained in A8). The red banner is intentional:
the demand is **oversaturated**.

![Red-light tab](img/17_tab_redlight.png)

**Red-Light Enforcement.** No violations. The virtual signal gave A a continuous green, so no car could cross on red.

![Data export](img/18_tab_data.png)

**Data Export.** Download the counts as CSV.

## A8. The signal timing plan (Studio 04)

The counts measured in step 5 flow straight into **04 · Signal Timing Plan**:

![Signal plan](img/20_signal_plan.png)

![The calculation with this video's numbers](img/21_signal_plan_math.png)

**Reading the maths with these numbers** (Part B §11–13):

1. **Flow per phase.** Approach A carried 60 PCU in 60 s, i.e. 3,600 PCU/h. The saturation flow is 1,900 PCU/h per
   lane × 2 lanes = 3,800 PCU/h. So the **flow ratio** is y₁ = 3,600 / 3,800 = **0.947**. Likewise
   y₂ = 1,080 / 3,800 = **0.284**.
2. **Critical flow ratio.** Y = y₁ + y₂ = **1.232**. Above 1, the intersection cannot serve the demand however the
   green is split. This is the "oversaturated" regime.
3. **Cycle.** Webster's optimum C₀ = (1.5 L + 5) / (1 − Y) has no meaning for Y ≥ 1, so the cycle is held at the
   maximum, **C = 120 s**. With lost time L = 8 s (4 s per phase), C − L = 112 s of green.
4. **Split.** Greens proportional to the flow ratios, which equalises the degree of saturation on both phases:
   - g₁ = 0.947 / 1.232 × 112 ≈ **86.2 s**;
   - g₂ = 0.284 / 1.232 × 112 ≈ **25.8 s**.

   The bounded allocation then keeps them within the minimum and maximum green.
5. **Delay** (Webster's three-term formula with a time-dependent overflow term, because X > 1):
   - the intersection's configured fixed plan (41 s / 41 s in 90 s) gives **424.10 s/veh**;
   - the optimised plan gives **204.43 s/veh**, **−51.8 %**.

**An honest caveat.** This road actually has no signal; the two directions flow at the same time. The `default.json`
topology makes A and B *take turns*, which is why the demand looks "oversaturated". To study a real junction, choose a
topology that matches it (four-way, T-junction, ...) and film its approaches.

> **Bug found here and fixed:** for the same counts, Studio 01 and this page showed different "fixed baseline"
> delays (677.59 vs 703.21 s/veh in an earlier run). Studio 01 used the configured fixed plan, this page an even
> split. That configured plan was also *infeasible*: 42 + 42 s of green + 8 s lost time in a 90 s cycle. Both pages
> now use the same, feasible plan, and the loader rejects impossible plans.

## A9. Model evaluation (Studio 02)

![Model evaluation](img/22_model_evaluation.png)

The detector's accuracy on its held-out test split (805 images):

- **mAP@0.5 = 0.944** over 7 classes.
- On the 4 classes COCO also has, the fine-tuned model reaches 0.931 versus COCO's 0.727 (**+0.204**). Comparing the
  7-class mean with the 4-class COCO mean would not be like-for-like, and the page says so.
- Per-class AP table and chart, count accuracy (MAE **0.371** vehicles per image, R² **0.801**), the PCU ablation, the
  domain-gap check and the training curves.

> The count-accuracy figures were re-measured during this test with the app's new class-agnostic NMS. They were MAE
> 0.395 and R² 0.785 with per-class NMS.

## A10. Live CCTV (Studio 03) with the same video as a "camera"

The live studio accepts any OpenCV source. I typed the video's file path into **Custom Network RTSP / IP Camera**
and pressed **Start Stream**:

![Live CCTV streaming the video](img/23_live_cctv_streaming.png)

The KPIs are measured live:

- capture rate about 27 fps (the file's own 30 fps);
- inference about 12 fps on this CPU;
- buffer drop rate;
- watchdog health.

The viewport shows the NEMA ring status and each vehicle's speed.

> **Behind the scenes.** A reader thread keeps only the **newest** frame (a queue of size 1). When inference is slower
> than the camera, older frames are dropped, which keeps the delay low. That is the high drop rate, and it is
> intended. The **watchdog** expects a fresh frame every 2.5 s, and also catches a *frozen* picture (identical frames
> for 3 s). If either fails, it hands control to a fixed-time fallback through a proper yellow/all-red clearance (§15).
>
> **Bug found here and fixed:** a video *file* has no camera clock, so OpenCV read it as fast as it could decode:
> 71 fps for a 30 fps clip. 94 % of frames were dropped, and speeds came out 2.4× too high (165 km/h). Files are now
> replayed at their native frame rate.
>
> **Limit:** this studio uses the *uncalibrated* default ground plane, so its km/h values are approximate. Distant
> cars read too slow.

![Preemption dispatcher](img/24_live_cctv_preemption.png)

![8-phase telemetry](img/25_live_cctv_telemetry.png)

The **Emergency Vehicle Preemption Dispatcher** forces the signal to clear and serve one movement (§16).

**Automatic** preemption cannot trigger from this video, because none of the detector's 7 classes is an emergency
vehicle. Preemption is manual until such a class is trained.

## A11. RL digital twin (Studio 05)

![Digital twin](img/26_rl_twin.png)

The digital twin runs the SUMO micro-simulation step by step, with the chosen controller (PPO, rule-based or fixed)
switching a real SUMO signal. Its injected traffic is a demonstration schedule, not the camera.

![Policy playground](img/27_rl_playground.png)

The **policy playground** puts the same queue state to three controllers:

- **fixed-time:** switch after its fixed green;
- **rule-based:** switch when the other road's queue is 2 vehicles longer;
- **PPO:** the trained neural network.

It shows each decision with its reason, and the exact vectors the network sees:

- 6 features for v1;
- 12 log-scaled features for v2, the deployed model.

![Benchmarks](img/28_rl_benchmarks.png)

The **benchmarks** come from 10 paired SUMO runs on test seeds never used in training. Each card states whether the
difference from fixed-time is significant (95 % confidence interval):

- PPO v2 is no different under normal demand (+0.4 %);
- PPO v2 is 6.0 % better under unbalanced stress demand;
- the rule-based controller is 10.6 % better under stress.

![Side-by-side replay](img/29_rl_replay.png)

The **side-by-side replay** plays back recorded SUMO runs: the same traffic and seed under each controller, with
real vehicle positions. Blue cars are moving and red cars are halted.

## A12. NEMA dual-ring controller (Studio 06)

![NEMA dual ring](img/30_nema.png)

The standard 8-phase controller used in North America (§18):

- Two rings run side by side: ring 1 has phases 1–4, ring 2 has phases 5–8.
- A **barrier** separates the north-south stage from the east-west stage. Both rings must reach it before either
  crosses, so conflicting movements can never be green together.

You can step it, fast-forward it or auto-play it.

![Demand and preemption](img/31_nema_demand.png)

## A13. Arterial green wave (Studio 07)

![Time-space diagram](img/32_corridor_tsd.png)

A 3-junction corridor with a 90 s common cycle, timed for 45 km/h progression:

- Each junction's offset = distance ÷ speed.
- The green bands on the **time-space diagram** show a platoon passing all three junctions without stopping.

![Corridor audit](img/33_corridor_audit.png)

The **audit** tab shows the measured SUMO result over 10 paired seeds: green-wave offsets versus simultaneous offsets
give −38.1 % travel time and −65.8 % stops in the progressed direction.

## A14. The YouTube URL mode, tested directly

Choose **Ingest Mode → YouTube Video URL**, paste the link and press **Fetch YouTube Clip**:

![YouTube clip fetched](img/40_youtube_fetched.png)

The app downloads the video with **yt-dlp** and cuts it to the chosen maximum duration with FFmpeg. Here that took
10 s. The clip then goes through exactly the same pipeline:

![YouTube clip analysed](img/41_youtube_results.png)

On this telephoto street scene the detector finds the buses with high confidence (0.91), even with heavy occlusion.
But the default lane preset does not match this street, so the counts are not meaningful until you load lanes drawn for
this view (as in A3).

Two observations:

- YouTube answers the same request differently from minute to minute. During the test, one fetch failed with
  "Requested format is not available" while the identical call worked from the command line, and downloads were
  capped at 640x360. The downloader now tries three configurations, best quality first, so clips arrive at
  1280x720 (Part C, Y17).
- The road video that YouTube refused earlier in the day (HTTP 403) now downloads in the app, through the fallback
  configurations. If every configuration fails, the app shows yt-dlp's error message instead of crashing.

![The previously refused video, now fetched](img/42_youtube_blocked.png)


# Part B. How it works

This part explains every concept OptiFlow uses, in the order data flows through the system:

`video -> detection -> tracking -> lanes/counting -> ground plane -> speed/queue -> signal timing -> control -> simulation/evaluation`

Each section has five parts: what the concept is, why OptiFlow needs it, how this code does it (file:line, formula, real parameter values), a small worked example, and its limits. File references look like `src/analysis/ipm.py:123`. Measured results are quoted only from `reports/results_summary.json` or `reports/figures/*.json`, and the file is named each time. Every other number is arithmetic on code defaults. Those are examples, not measurements.

### Table of contents

**A. Perception (camera to counts)**
1. Video ingest: stride, fps, duration
2. YOLOv8 detection and mAP
3. ByteTrack multi-object tracking (8-D Kalman filter, two-stage association)
4. Lane ROIs and point-in-polygon
5. Counting once per track, with hysteresis
6. Passenger Car Units (PCU) and the SUMO-calibrated PCU experiment

**B. Geometry and motion (pixels to metres)**
7. Inverse perspective mapping (IPM) and the 4-point homography
8. Kinematics: per-vehicle ground Kalman filter, halted vs flowing, queue length

**C. Signal timing and control**
9. Actuated control (min green, gap-out, max-out, phase skipping)
10. ITE clearance intervals (yellow and all-red)
11. Webster optimal cycle and green split
12. Delay model (Webster plus time-dependent overflow)
13. Three-regime optimiser
14. Critical flow for phases serving several approaches
15. Fail-safe watchdog
16. Emergency-vehicle preemption
17. Red-light violation detection
18. NEMA TS2 dual-ring 8-phase controller

**D. Simulation, learning and evaluation**
19. SUMO micro-simulation environment
20. PPO reinforcement learning
21. Live policy deployment
22. Digital-twin co-simulation
23. Arterial green wave (corridor coordination)
24. Evaluation statistics
25. Persistence and telemetry database
26. *(added)* The SUMO baseline controllers: Fixed-Time and Rule-Based

**Glossary**

---

## A. Perception

### 1. Video ingest: frame sampling stride, fps probing, duration

**What it is.** A video is a sequence of still frames shown at a fixed rate, measured in frames per second (fps). *Probing* the fps means reading that rate from the file header. The *stride* is how many frames you skip: stride 1 analyses every frame, and stride 3 analyses frames 0, 3, 6, and so on. The duration is the length of real time the analysed frames cover.

**Why OptiFlow needs it.** Ingest is the first stage. Every later time-based quantity (vehicle speed, flow in PCU per hour, hysteresis dwell time, actuator timers) depends on converting a frame index into seconds. A wrong fps makes every flow and speed wrong.

**How this code does it.**
- `src/inference/analyze_video.py:109` `count_clip(...)` and `app/components/video.py:87` `run_on_video(...)` are the two analysis drivers. Studio 01 uses the second one.
- fps probe: `cv2.VideoCapture(...).get(cv2.CAP_PROP_FPS)`. If the file reports 0 or nothing, the code falls back to **25.0 fps** (`analyze_video.py:122-127`, `app/components/video.py:42` `probe_fps`). A code comment records the old bug: when fps was not probed, frame numbers were treated as seconds and flows came out about 12x too low (`video.py:105`).
- Stride: `VehicleDetector.track_video(source, stride)` passes `vid_stride=stride` to Ultralytics and yields `(i * stride, result)`. The yielded index is therefore the true frame index (`src/models/detector.py:167-190`). The default is `config.FRAME_STRIDE = 1` (`src/config.py:96`). The Studio 01 slider allows 1 to 8 (`app/studios/1_Intersection_Analysis.py:108`).
- Timestamp of a frame: `ts = idx / fps` (`analyze_video.py:140`).
- Duration: `duration_s = (last_idx + 1) / fps` (`analyze_video.py:153`). The `+1` is deliberate. Frames 0 to last_idx span last_idx + 1 frame intervals. The comment notes that the older `last_idx / fps` gave zero for a 1-frame clip and overstated flow by 25 % on a 5-frame clip.
- Keyframes for the UI are captured every `max(4, stride*4)` processed frames (`video.py:115`).

**Worked example.** A 30 fps clip with 900 frames, analysed at stride 3:
- Analysed frame indices are 0, 3, ..., 897, which is 300 frames. `last_idx = 897`.
- `duration_s = (897 + 1) / 30 = 29.93 s`.
- Frame 450 has the timestamp `450 / 30 = 15.0 s`.

**Limits.**
- Strides above 2 can lose short-lived vehicles. The UI caption cites a measured case (4 cars at stride 1 versus 2 at stride 3).
- Variable-frame-rate files (common from phones) report one nominal fps, so timestamps can drift.

---

### 2. YOLOv8 detection: the fine-tuned 7-class model, confidence, NMS, mAP@0.5

**What it is.** YOLOv8 is a single-pass convolutional neural network. It takes an image and outputs bounding boxes, each with a class label and a confidence score between 0 and 1. Overlapping duplicate boxes are removed by *non-maximum suppression (NMS)*: keep the highest-scoring box, then delete any box whose overlap with it (IoU) exceeds a threshold. *mAP@0.5* (mean Average Precision at IoU 0.5) is the standard accuracy score:
- A prediction counts as correct if its box overlaps a ground-truth box of the same class with IoU of at least 0.5.
- For each class, average precision is the area under that class's precision-recall curve.
- mAP is the mean over all classes.

**Why OptiFlow needs it.** Detection is the only learned perception step. Lane assignment, counting and PCU weighting are geometry and bookkeeping applied to its output (`src/models/detector.py:1-6`).

**How this code does it.**
- Wrapper class: `VehicleDetector` (`src/models/detector.py:59`).
- Weights: `models/yolov8n_traffic_best.pt` if present, otherwise the COCO `yolov8n.pt` (`src/config.py:21-26`).
- Classes, in order (`src/config.py:43-51`): car, motorcycle, autorickshaw, van, tractor, bus, truck. Alternative spellings are mapped by `CLASS_ALIASES`, for example "rickshaw" becomes autorickshaw and "lorry" becomes truck (`config.py:54-70`).
- Inference settings (`src/config.py:36-39`): `IMGSZ = 640`, `CONF_THRESHOLD = 0.10`, `IOU_THRESHOLD = 0.45` (the NMS overlap threshold), `MAX_DET = 300`.
- The low 0.10 confidence threshold is deliberate. It lets weak boxes reach ByteTrack's second association stage (section 3).
- NMS is **class-agnostic** (`agnostic_nms=True`, added on 2026-12-04): overlapping boxes are merged whatever their class. With per-class NMS, one truck could keep a "bus" box *and* a "truck" box, become two tracks, and be counted twice (Part C).
- Output is plain dicts `{track_id, bbox (x1,y1,x2,y2), class_id, class_name, confidence}` (`detector.py:192`).

**Measured results** (all from `reports/results_summary.json`):
- Fine-tuned model on its own test split: mAP@0.5 = **0.944**, mAP@0.5:0.95 = **0.782**. Per-class AP50 ranges from 0.902 (motorcycle) to 0.976 (autorickshaw).
- Fair comparison (`detection_fair`), same test split restricted to the 4 COCO-compatible classes (car, motorcycle, bus, truck): COCO baseline mAP@0.5 = 0.727, fine-tuned = 0.931, an improvement of +0.204.
- Counting accuracy (`count`, 805 test images, class-agnostic NMS, confidence 0.25): count MAE = 0.371 vehicles per image, bias = +0.26 (slight over-count), exact-match rate 76.0 %, R² = 0.801, Pearson r = 0.941.

**Worked example (IoU).**
- A predicted box (100,100)-(200,200) and a ground-truth box (120,100)-(220,200).
- Intersection = 80 x 100 = 8000. Union = 10000 + 10000 - 8000 = 12000. IoU = 8000 / 12000 = 0.667.
- 0.667 is at least 0.5, so it counts as a true positive for mAP@0.5. It survives NMS against the other box only if the two are different predictions with IoU at most 0.45. Here the IoU is 0.667, so the lower-scoring box would be suppressed.

**Limits.**
- Measured accuracy is on the merged dataset's test split. The external Pakistani-traffic check in `results_summary.json` (`domain_gap`) is explicitly "qualitative only: no mAP".
- `scripts/count_accuracy.py` measures counts at `conf=0.25`, but the live pipeline runs at 0.10. At 0.10 the same test set gives MAE 0.609 and R² 0.535 (measured during the Part C test, not in `results_summary.json`). Which threshold to publish is an open decision.
- None of the 7 classes is an emergency vehicle. This matters for section 16.

---

### 3. ByteTrack multi-object tracking

**What it is.** A tracker gives each vehicle a persistent ID across frames, so the same car is not counted 50 times. ByteTrack does this with three pieces:
- A motion model (a Kalman filter) that predicts where each known track's box will be in the next frame.
- An association step that matches predicted boxes to new detections by overlap.
- A key trick: it also uses *low-confidence* detections to rescue tracks that are partly occluded.

**Why OptiFlow needs it.** Counting (section 5), speed (section 8), preemption confirmation (section 16) and violation detection (section 17) all key on `track_id`. Detections without an ID are skipped by the counter (`src/analysis/counting.py:41-42`).

**How this code does it.** OptiFlow calls `model.track(..., tracker="bytetrack.yaml", persist=True)` (`src/models/detector.py`). `persist=True` keeps tracks from frame to frame; because Ultralytics then never resets the tracker when the video changes, `VehicleDetector.reset_tracking()` clears it before every new video or live session (added 2026-12-04, Part C). It uses the stock Ultralytics config. There is no project copy of the YAML. The installed package is `ultralytics 8.4.171` (the `.dist-info` folder name).

*Configuration* (`.venv/Lib/site-packages/ultralytics/cfg/trackers/bytetrack.yaml`):

| key | value | meaning |
|---|---|---|
| `track_high_thresh` | 0.25 | detections at or above this go to stage-1 matching |
| `track_low_thresh` | 0.1 | detections strictly between 0.1 and 0.25 go to stage-2 matching |
| `new_track_thresh` | 0.25 | an unmatched detection starts a new track only if its score is at least this |
| `track_buffer` | 30 | a lost track is kept for 30 *processed* frames before deletion |
| `match_thresh` | 0.8 | maximum cost (1 - similarity) accepted in stage 1 |
| `fuse_score` | True | stage-1 cost multiplies IoU by the detection score |

*The 8-dimensional Kalman filter* (`ultralytics/trackers/utils/kalman_filter.py`, class `KalmanFilterXYAH`).

The state of each track is `[x, y, a, h, vx, vy, va, vh]`:
- `x, y` is the box centre in pixels.
- `a` is the aspect ratio (width / height).
- `h` is the height in pixels.
- `vx, vy, va, vh` are the rates of change of those four numbers per frame.

Why 8 numbers? A box needs 4 numbers to describe it. A constant-velocity model needs each of those 4 numbers plus its velocity, which gives 4 x 2 = 8. Aspect ratio plus height is used instead of width plus height because the aspect ratio of a vehicle changes little, so it can be given very low noise.

- **Predict:** `mean_new = F * mean` and `P_new = F P F^T + Q`.
  - `F` is the 8x8 identity with `dt = 1` frame placed in the upper-right block. So each position gains its velocity: `x <- x + vx`.
  - `Q` (motion noise) scales with box height. The position standard deviation is `h/20` and the velocity standard deviation is `h/160`. Aspect-ratio noise is tiny (`1e-2` and `1e-5`).
  - Effect: big, near boxes are allowed to move more pixels than small, far ones.
- **Update:** project the state to measurement space, `H = [I4 | 0]`, so only `(x, y, a, h)` are observed. Then compute the Kalman gain by solving with the projected covariance (`np.linalg.solve`), and correct: `mean += K * (z - H mean)`, `P -= K S K^T`.
- **Initiate:** velocities start at zero. Position standard deviation is `2*h/20`, velocity standard deviation is `10*h/160`.

*Two-stage association* (`ultralytics/trackers/byte_tracker.py`):
1. Split the detections. High: score at least 0.25. Low: score between 0.1 and 0.25 (`byte_tracker.py:331-332`).
2. **Stage 1:** match all active and lost tracks against high-score detections.
   - Cost = `1 - IoU x score`, because `fuse_score` is on: `fuse_sim = iou_sim * det_scores`, `cost = 1 - fuse_sim`.
   - Solve the assignment with threshold 0.8 (`byte_tracker.py:391`).
3. **Stage 2:** match the tracks still unmatched against the *low-score* detections using **IoU only**, with threshold 0.5 (`byte_tracker.py:443-446`). This is the ByteTrack idea: a half-occluded car scored 0.15 still continues its track instead of being dropped.
4. Unconfirmed (one-frame-old) tracks are matched with leftover high detections at threshold 0.7 (`byte_tracker.py:475`).
5. Leftover detections with score at least 0.25 start new tracks. Lost tracks older than `track_buffer` frames are removed (`byte_tracker.py:495, 504`).

*Hungarian matching.* "Hungarian" is the textbook name for solving the linear assignment problem: pair tracks and detections so the total cost is minimal and each is used at most once. The code actually calls `lap.lapjv` (the Jonker-Volgenant algorithm) with `cost_limit = thresh` (`ultralytics/trackers/utils/matching.py:41-43`), or SciPy's `linear_sum_assignment` as a fallback. JV solves the same problem faster. The result is the same optimal matching.

**Worked example.**
- A track's predicted box overlaps a new detection with IoU 0.70, and the detection score is 0.9. Stage-1 cost = 1 - 0.70 x 0.9 = 0.37. That is at most 0.8, so they can match.
- If that car is half hidden and scores 0.18, it is a low detection. In stage 2 the cost is 1 - IoU = 0.30. That is at most 0.5, so the track continues.
- Track buffer: at 30 fps and stride 1, 30 frames = 1.0 s. At stride 3, 30 processed frames = 90 raw frames = 3.0 s.

**Limits.**
- Pure IoU association fails when a box moves more than its own width between processed frames. This happens at high stride or with fast vehicles near the camera, and it causes ID switches. Section 8's glitch gate exists because of this.
- `track_buffer` counts processed frames, not seconds, so occlusion tolerance changes with stride.
- Kalman noise is in pixels and scaled by box height. It is not physical. Real metric motion is modelled separately in section 8.

---

### 4. Lane ROIs: polygons, anchor point, point-in-polygon, scaling

**What it is.** An ROI (region of interest) is a polygon drawn on the image around one lane. A vehicle belongs to a lane if a chosen point of its box lies inside the polygon. The *point-in-polygon* test answers that with *ray casting*: shoot a horizontal ray from the point. If it crosses the polygon's edges an odd number of times, the point is inside.

**Why OptiFlow needs it.** Lanes map to approaches (North, South, ...), approaches map to signal phases, and phases get green time. Lane assignment is "a geometric operation, not a learned task" (`src/analysis/roi.py:1-5`).

**How this code does it.**
- `LaneROI` (`roi.py:34`) holds `lane_id`, `approach`, `polygon`, `buffer_px = 3.0`, `hysteresis_frames = 3`.
- **Anchor point = bottom-centre of the box**, `((x1 + x2)/2, y2)` (`roi.py:42-45`). This is the point where the tyres touch the road. The box centre would sit at roof height and fall into the wrong lane for tall vehicles.
- `point_in_polygon` (`roi.py:48-66`) is the even-odd ray-casting test.
- `buffer_polygon` (`roi.py:69-80`) shrinks each polygon 3 px toward its centroid before testing. This reduces flicker at shared lane edges. `ZoneTracker` uses the buffered polygons (`roi.py:91-93`).
- Scaling: ROIs are stored in pixels with the resolution they were drawn at (`frame_width`/`frame_height`, default 1280x720).
  - `fit_rois_to_frame` (`roi.py:214`) calls `scale_rois_to_resolution` (`roi.py:143`), which multiplies x by `sx = W_video / W_roi` and y by `sy = H_video / H_roi`.
  - The buffer is scaled too: `buffer_px = max(1, buffer_px * min(sx, sy))`.
  - Studio 01 calls this on the first frame (`app/studios/1_Intersection_Analysis.py:432-437`).

**Worked example.**
- A preset drawn at 1280x720 is used on a 768x432 clip. `sx = 768/1280 = 0.6` and `sy = 432/720 = 0.6`.
- The vertex (640, 500) becomes (384, 300). The buffer becomes `max(1, 3 x 0.6) = 1.8 px`.
- A car box (350, 250)-(420, 310) has anchor (385, 310). That anchor is tested against the scaled polygon.

**Limits.**
- Overlapping lane polygons put a vehicle into several lanes for the kinematic queue (section 8), because that path tests the **unbuffered** polygon and appends the vehicle to every lane it is in (`src/analysis/kinematics.py:237, 252-254`). The counter avoids double counting (section 5); the halted-PCU queue does not.
- Lane order matters: `_lane_at` returns the *first* matching ROI (`roi.py:99-101`).
- `buffer_polygon` moves vertices toward the centroid. It is not a true polygon offset, so very thin or concave lanes can deform.

---

### 5. Counting: once per track, with time-based hysteresis

**What it is.** *Hysteresis* means a state change needs persistent evidence, not one sample. Here, a vehicle is "in lane L" only after its anchor has been inside L for several consecutive observations or for a minimum dwell time. Counting *once per track* means each track ID adds at most 1 to the totals, however many lanes it visits.

**Why OptiFlow needs it.** Counts become PCU, then flow (PCU/h), then Webster greens. Double counts inflate demand. The code comment says that counting once per lane double-counted **35 % of tracks** on a real clip (`src/analysis/counting.py:20-25`, a code comment, not in a results file).

**How this code does it.**
- `ZoneTracker.update` (`src/analysis/roi.py:104-137`) keeps per-track state `{confirmed, candidate, count, hyst, since}`.
- If the raw lane equals the candidate, `count += 1`. Otherwise the candidate resets with `count = 1` and `since = now`.
- A lane is confirmed when either condition holds:
  - `count >= hysteresis_frames` (3 consecutive observations), **or**
  - `count >= 2 and (now - since) >= hysteresis_frames / HYSTERESIS_REFERENCE_FPS`, where `HYSTERESIS_REFERENCE_FPS = 15.0` (`roi.py:84`). That is a dwell of `3/15 = 0.2 s`.
- The time rule was added because at stride 3, needing 3 processed frames meant 9 raw frames, and vehicles were missed (`roi.py:105-108`).
- On confirmation the tracker emits EXIT (old lane) and ENTER (new lane) events.
- `LaneCounter.update` (`src/analysis/counting.py`) counts only ENTER events, and only if the track is not already in `_counted_tracks`. So the vehicle is credited to the **first** lane it is confirmed in.
- The vehicle's **class** is decided by a vote over every detection of the track, each vote weighted by box area (`LaneCounter.class_of`, added 2026-12-04). The label flickers from frame to frame (a truck reads car / truck / bus), and far-away views are small and unreliable: on the test video one skip truck was read as "car" in 270 frames and "truck" in 129, but the near, large views make it a truck.
- `counts_by_approach` sums lanes into approaches.

**Worked example.**
- **30 fps, stride 1:** observations are 0.033 s apart. On the 3rd consecutive frame `count = 3`, so the lane is confirmed 0.067 s after first entry. (The time rule would need 0.2 s, so the frame rule wins.)
- **30 fps, stride 3:** observations are 0.1 s apart. 2nd observation: count = 2, dwell 0.1 s, which is less than 0.2, so not yet confirmed. 3rd observation: count = 3, confirmed.
- **30 fps, stride 8:** observations are 0.267 s apart. 2nd observation: count = 2, dwell 0.267 s, which is at least 0.2, so it is confirmed on the 2nd observation.
- Car #17 is confirmed in North_L1 and later drifts into North_L2. North_L1 gets +1 car. The ENTER into L2 is recorded in `_visited` but not counted again.

**Limits.**
- A vehicle seen in only one processed frame is never counted.
- The credited lane is the first confirmed lane, not necessarily the lane it used at the stop line.
- An ID switch (new track ID for the same car) produces a second count.

---

### 6. PCU (passenger car units) and the SUMO-calibrated PCU experiment

**What it is.** A PCU factor expresses a vehicle as an equivalent number of cars, by how much road capacity it uses. A bus "is worth" more than a car; a motorcycle less.

**Why OptiFlow needs it.** Mixed South-Asian traffic makes raw vehicle counts a poor demand measure. Flows q in Webster's method are in PCU/h, and halted queues are reported in PCU (section 8).

**How this code does it.**
- Factors (`src/config.py:74-83`): motorcycle 0.5, car 1.0, autorickshaw 1.5, van 1.5, bicycle 0.3, tractor 3.0, bus 3.5, truck 3.5. Anything unknown gets `DEFAULT_PCU = 1.0`.
- The config honestly marks every value "NOT VERIFIED against IRC:106-1990 document text".
- `counts_to_pcu = sum(count x pcu_for(class))` (`src/analysis/pcu.py:16`). Then `pcu_per_hour = pcu x 3600 / window_s` (`src/analysis/flow.py:8`).

*SUMO calibration* (`scripts/calibrate_sumo_pcu.py`):
- For each class alone, a queue builds on one lane behind a **120 s red**, then the light turns green.
- An induction loop at the stop line records crossings. Simulation step 0.1 s, seeds 1-3.
- Saturation headway = **median headway from the 5th queued vehicle onward** (HCM practice: start-up lost time excluded; `FIRST_COUNTED = 5`, line 41).
- `effective PCU = h_class / h_car`, and `saturation flow = 3600 / h_car`.

Results (from `reports/results_summary.json`, `pcu_sumo.calibration`):

| Class | Saturation headway (s) | Effective PCU in SUMO | Literature PCU (config) |
|---|---|---|---|
| car | 1.70 | 1.00 | 1.0 |
| motorcycle | 1.46 | 0.86 | 0.5 |
| autorickshaw | 1.53 | 0.90 | 1.5 |
| bus | 3.10 | 1.82 | 3.5 |
| truck | 2.10 | 1.24 | 3.5 |

The calibrated saturation flow is 2117.6 veh/h/lane.

The paired-seed experiment in the same file (scenario `mixed`, 10 seeds) compares Webster plans built from different weightings:
- Literature PCU vs naive counts: delay **worse** by 3.97 s/veh (95 % CI of the reduction: [-5.73, -2.21] s).
- Calibrated PCU vs naive counts: +0.006 s (CI [-0.57, +0.58] s), meaning no detectable difference.
- In `mixed_high`, literature PCU raised mean delay from 57.2 s to 150.3 s.

**Worked example.**
- One minute of North approach traffic: 10 cars, 20 motorcycles, 2 buses.
- Raw count = 32 vehicles. PCU = 10x1.0 + 20x0.5 + 2x3.5 = 10 + 10 + 7 = **27 PCU**.
- Flow = 27 x 3600 / 60 = **1620 PCU/h**.
- With the SUMO-calibrated factors: 10 + 20x0.86 + 2x1.82 = 30.8 PCU, which is 1849 PCU/h.

**Limits.**
- The literature factors are unverified, and in SUMO they made plans worse (above). Say this openly at a viva.
- The calibrated factors describe SUMO's car-following models, not real Pakistani traffic. The script says so itself (lines 8-10).
- PCU depends on context (lane discipline, grade, speed). One number per class is a simplification.

---

## B. Geometry and motion

### 7. Inverse perspective mapping (IPM) and the 4-point homography

**What it is.** A camera sees the road in perspective: far things look small, and one pixel near the horizon covers many metres. *Inverse perspective mapping* undoes this for points on the flat road. It maps pixel (u, v) to ground (X, Y) in metres. For a flat plane this mapping is exactly a *homography*, a 3x3 matrix H used in *homogeneous coordinates*:

- A 2-D point (u, v) is written as the 3-vector (u, v, 1).
- Multiplying gives `[X', Y', W]^T = H [u, v, 1]^T`.
- The real coordinates are `X = X'/W` and `Y = Y'/W`. Dividing by W is what creates the perspective "shrinking". A plain linear map cannot do that.

H has 9 entries, but multiplying H by any nonzero constant gives the same mapping (the W division cancels it). So only **8 unknowns** remain, and `h33 = 1` is fixed by convention.

Each point pair (u, v) -> (X, Y) gives **2 equations**:

```
X = (h11 u + h12 v + h13) / (h31 u + h32 v + 1)
Y = (h21 u + h22 v + h23) / (h31 u + h32 v + 1)
```

Multiply out the denominators and both become *linear* in the h's. So **4 point pairs give 8 linear equations for 8 unknowns**. This is the Direct Linear Transform (DLT). No three of the four points may be collinear, otherwise the system is singular.

**Why OptiFlow needs it.** Speed in km/h, queue length in metres, and distance to the stop line (used by preemption) all need metres, not pixels. Without IPM a car far away would appear slower than a near car at the same real speed.

**How this code does it** (`src/analysis/ipm.py`).
- `_compute_matrices` (`ipm.py:115-121`) calls `cv2.getPerspectiveTransform(src, dst)`. It builds exactly the 8x8 linear system above from 4 correspondences and solves it directly. The inverse `np.linalg.inv(H)` is kept for ground-to-pixel conversion.
- `pixel_to_ground` (`ipm.py:123`) uses `cv2.perspectiveTransform`, which applies H and the W-division.
- **Default plane** (`_default_calibration`, `ipm.py:46-66`, used when nobody has surveyed):
  - Image trapezoid: (0.35w, 0.25h), (0.65w, 0.25h), (0.85w, 0.95h), (0.15w, 0.95h).
  - It maps to a road rectangle **7 m wide x 30 m long**: far edge Y = 30, stop line Y = 0.
  - The docstring calls this a heuristic and "UNCALIBRATED". An earlier 50 m depth made speeds about 1.7x too high.
- **Surveyed calibration:** `IPMTransformer.from_survey(image_points, road_width_m, length_m, img_shape)` (`ipm.py:69-100`).
  - Points are given in the order far-left, far-right, near-right, near-left, with the near edge on the stop line.
  - It rejects non-convex or self-intersecting quads with a cross-product sign test (`ipm.py:88-95`), because those give a singular or folded H.
  - Ground points are `(0, L), (W, L), (W, 0), (0, 0)`.
  - The UI is `app/components/ipm_editor.py:72` `render_ipm_calibrator`. Defaults are 7.0 m and 30.0 m (line 113), and it calls `from_survey` at line 144.
- **Far-edge clipping** (`ipm.py:135-138`): any Y beyond `far = maxY + 0.1 x (maxY - minY)` is clipped to `far`.
  - Reason: near the horizon one pixel can span about 0.62 m, which once produced 400 km/h speeds.
  - The near side is not clipped. Cars legitimately cross the stop line, and extrapolation toward the camera behaves well.
- Bird's-eye view: `warp_perspective` (`ipm.py:168`) builds a second homography from the 4 image points to an output rectangle and warps the frame with `cv2.warpPerspective`. The editor draws a 5 m grid at 12 px/m (`ipm_editor.py:56-69`). If the calibration is right, lane lines come out parallel.
- Distance to the stop line: `|Y(bottom-centre) - 0|` (`ipm.py:148-155`). Queue length is the maximum of that over halted vehicles (`ipm.py:157-166`).

**Worked example** (the default plane on a 768x432 frame; values computed with the code).
- Image corners: far-left (268.8, 108), far-right (499.2, 108), near-right (652.8, 410.4), near-left (115.2, 410.4).
- The resulting H, as computed by the code:

  ```
  [[ 0.05800,  0.02946, -18.77 ]
   [ 0.00000, -0.18939,  77.73 ]
   [ 0.00000,  0.00842,   1.00 ]]
  ```

- Take the centre column u = 384:

  | Image row v | Ground Y (m) | Note |
  |---|---|---|
  | 410.4 (bottom edge) | 0.00 | the stop line |
  | 300 | 5.93 | |
  | 200 | 14.85 | |
  | 108 (far edge) | 30.00 | |
  | 60 (beyond the far edge) | 33.0 | raw value is larger; clipped to 30 + 0.1 x 30 |

- Metres per pixel near the camera: (5.93 - 0) / (410.4 - 300) = 0.054 m/px. Near the far edge: (30 - 14.85) / (200 - 108) = 0.165 m/px. That is 3x the perspective stretch, which IPM removes.
- Check of the W-division at the bottom-centre pixel (384, 410.4):
  - `W = 0.00842 x 410.4 + 1 = 4.456`.
  - `Y' = -0.18939 x 410.4 + 77.73 = 0.0`.
  - So `Y = 0 / 4.456 = 0 m`.

**Limits.**
- It is valid only for points on the flat road plane. The bottom-centre anchor is on the road; anything elevated is not.
- The default plane is a guess. Until four real points are surveyed, every metre and km/h is approximate.
- A single homography assumes one flat plane. `MultiApproachIPM` (`src/analysis/ipm_calibration.py:76`) allows one homography per approach.

---

### 8. Kinematics: per-vehicle ground Kalman filter, glitch gate, halted vs flowing, queue length

**What it is.** A *Kalman filter* estimates a hidden state (here, position and velocity on the road) from noisy measurements (the projected anchor point). It alternates two steps:
- **predict:** where the vehicle should be now, given its previous velocity;
- **update:** blend that prediction with the new measurement, weighted by how uncertain each one is.

The weight is the *Kalman gain*.

**Why OptiFlow needs it.** The adaptive actuator and HUD need to know which vehicles are *waiting* (the queue) and which are *moving* (discharging). Differentiating raw positions frame-to-frame amplifies box jitter into absurd speeds. A filter gives smooth speeds in m/s.

**How this code does it.**

*Filter* (`src/analysis/kalman.py`, `ConstantVelocityKalman`):
- State `x = [X, Y, Vx, Vy]` in metres and m/s. Measurement `z = [X, Y]`, with `H = [[1,0,0,0],[0,1,0,0]]`.
- `F(dt)` is the identity with `dt` at positions (0,2) and (1,3) (`kalman.py:58-61`). So `X <- X + Vx dt`.
- Process noise is the white-noise-acceleration model, per axis: `Q = sigma_a^2 [[dt^4/4, dt^3/2],[dt^3/2, dt^2]]` (`kalman.py:63-71`).
- `R = sigma_meas^2 I`.
- Initialisation: velocity 0, `P = diag(R, 10^2, 10^2)` (`initial_speed_std = 10 m/s`).
- Update (`kalman.py:78-83`): innovation `y = z - Hx`, `S = HPH^T + R`, `K = P H^T S^-1`, `x += K y`, `P = (I - KH) P`.

*Parameters* (`src/analysis/kinematics.py:46-73`, `VehicleKinematics`):
- `sigma_accel = 3.0 m/s^2`, `sigma_meas_m = 0.5 m`. `_kf_params` stores this pair so the filter can be rebuilt after a glitch.
- Note the difference from section 3: ByteTrack's filter is 8-D, in pixels, with a fixed dt of 1 frame. This one is 4-D, in metres, with the true variable `dt` between processed frames.

*Pipeline in `VehicleKinematics.update`* (`kinematics.py:91-127`):
1. Project the anchor (bottom-centre) to ground with the IPM `pixel_to_ground`.
2. **Glitch gate:** if `jump / dt > MAX_PLAUSIBLE_MPS = 60 m/s` (216 km/h), treat it as an ID switch or box jump. Restart the filter at the new point instead of producing a huge speed (`kinematics.py:104-108`).
3. Otherwise `kf.step(ground, dt)` and `speed_km_h = |V| x 3.6`.
4. Classify with hysteresis (`kinematics.py:40-43, 114-123`):
   - speed < `HALTED_KMH = 5` km/h for at least `HALT_HOLD_S = 0.5 s` gives **HALTED**;
   - speed of at least `FLOWING_KMH = 15` km/h gives **FLOWING**;
   - between those, **CREEPING**.
   - A new vehicle starts as FLOWING.

*Per-frame snapshot* (`KinematicLaneCounter._build_snapshot`, `kinematics.py:269-320`):
- Per lane: halted count and PCU, flowing count and PCU, mean speed, and `queue_length_m = max distance-to-stop-line over halted vehicles`.
- Per approach: halted PCU summed over lanes, and queue = maximum over its lanes. `total_queue_m` sums the approaches.
- If no surveyed IPM is supplied, the default 7x30 m plane is rebuilt at the real frame size on the first frame (`set_frame_size`, `kinematics.py:193-206`).

**Worked example** (computed with the code). A car stopped in a queue moves slowly forward. Its projected Y readings are 20.0, 19.6, 19.2, 18.8 m, taken 0.4 s apart (for example 15 fps at stride 6):

| Step | Estimated Y (m) | Estimated Vy (m/s) |
|---|---|---|
| init | 20.0 | 0 |
| 1 | 19.606 | -0.973 |
| 2 | 19.203 | -0.997 |
| 3 | 18.801 | -1.002 |

- The speed converges to about 1.0 m/s, which is 3.6 km/h. That is below 5 km/h.
- After 0.4 + 0.4 = 0.8 s (at least 0.5 s) the car becomes HALTED and its PCU joins the queue.
- If it is the furthest halted car at Y = 18.8 m, the lane queue length is 18.8 m.
- Glitch gate: a track that jumps 30 m in 0.4 s implies 75 m/s, which is above 60, so the filter is reset.

**Limits.**
- Queue length is measured to the *anchor* of the last halted vehicle. It does not include that vehicle's length, and it is clipped at the far edge plus 10 % (33 m on the default plane).
- Halted PCU can double count across overlapping lane polygons (section 4 limits).
- Speeds are only as good as the IPM. On the default plane they are approximate.

---

## C. Signal timing and control

### 9. Actuated control (`AdaptiveActuator`)

**What it is.** An *actuated* signal reacts to detector demand instead of running fixed times:
- **Minimum green**: a safety floor.
- **Gap-out**: end the green early once the stream of vehicles has a gap longer than a threshold.
- **Max-out**: force the green to end after a ceiling, so waiting traffic is not starved.
- **Phase skipping**: do not give green to a phase nobody is waiting for.
- **Rest in green**: stay green if nobody else is waiting.

**Why OptiFlow needs it.** It is the second-by-second controller behind the Studio 01 HUD. It consumes the kinematic snapshot (section 8) every frame.

**How this code does it** (`src/decision/actuator.py`).
- Defaults (`actuator.py:76-90`): `min_green = config.MIN_GREEN = 7 s`, `max_green = config.MAX_GREEN = 90 s`, `yellow = 3.28 s`, `all_red = 1.88 s` (section 10), `gap_threshold_s = 3.0 s`.
- Demand signals:
  - `conflicting_queue` = halted PCU on approaches *not* served by the active phase.
  - Activity on the green = any lane of a served approach with `flowing_count > 0`, which refreshes `last_vehicle_seen_time`.
  - `headway_gap = now - last_vehicle_seen_time`.
- GREEN rules, evaluated in order (`actuator.py:199-228`):
  1. `elapsed < min_green` gives MIN_GREEN (hold).
  2. `conflicting_queue <= 0` gives REST_IN_GREEN.
  3. `max_timer >= max_green` gives MAX_OUT, which goes to yellow. The **max timer starts at the first conflicting call**, not at the start of green (`actuator.py:101-103, 192-197`). This is NEMA practice, because resting in green can last indefinitely.
  4. `active speed > 30 km/h and headway_gap < 2.5 s` gives DILEMMA_ZONE (extend).
  5. `headway_gap >= 3.0 s` gives GAP_OUT, which goes to yellow.
- YELLOW lasts `yellow_time`, then RED (all-red) lasts `all_red_time`. After that, the **next phase with a call** gets green (`_next_phase_with_call`, `actuator.py:133-142`). This is phase skipping. A phase has a call if a served approach has halted PCU or a flowing vehicle. With no snapshot, or no calls anywhere, it simply takes the next phase.
- `adopt_state` (`actuator.py:112-122`) lets it continue from a state set by the fail-safe (section 15), so the handover never skips yellow.

**Worked example** (4-way preset: P1 = North+South, P2 = East+West).
- t = 0: P1 turns green.
- At t = 4 s, 3 PCU halt on East, which is a conflicting call. The max timer starts at 4 s.
- Until t = 7 s: MIN_GREEN.
- North cars keep flowing until t = 20 s, then nothing moves on P1. At t = 23 s the headway gap is 3.0 s, so GAP-OUT and yellow starts.
- Yellow runs from 23 to 26.28 s, all-red from 26.28 to 28.16 s. P2 is green from about 28.2 s (the exact switch time depends on the frame times).
- If North traffic had never stopped, max-out would fire at 4 + 90 = 94 s.

**Limits.**
- The dilemma-zone rule (headway < 2.5 s) can never pre-empt the gap-out rule (gap of at least 3.0 s), because the two conditions cannot both hold. It only changes the *reason label*, not behaviour.
- The display's `time_remaining_s = max_green - elapsed` counts from the start of green, while the real max timer counts from the first conflicting call (`actuator.py:258`). The countdown shown can be wrong.
- Calls come from camera queues. A missed detection means a missed call, until the vehicle is seen.

---

### 10. ITE clearance intervals (yellow and all-red)

**What it is.**
- The **yellow change interval** is long enough that a driver at the critical distance can either stop comfortably or continue through legally. This removes the "dilemma zone".
- The **all-red clearance** gives a vehicle that entered on the last instant of yellow time to clear the conflict area before cross traffic gets green.

**Why OptiFlow needs it.** It is the safety layer between any two greens. The actuator, the fail-safe, preemption, NEMA, the SUMO env (rounded up) and the live policy all use these constants.

**How this code does it** (`src/decision/clearance.py`).
- Yellow: `Y = t_r + v / (2a + 2 g G)`, bounded to [3, 6] s (`ite_yellow_s`, line 36). Constants: `t_r = 1.0 s`, `a = 3.05 m/s^2` (10 ft/s^2), `g = 9.81`, grade `G = 0`.
- All-red: `R = (W + L) / v`, capped at 6 s (`ite_all_red_s`, line 53). `L = 6.1 m` design vehicle.
- Design defaults (lines 73-76): through speed 50 km/h with crossing width W = 20 m; left turn 30 km/h with path 15 m.

**Worked example.**
- Through movement, v = 50 / 3.6 = 13.889 m/s:
  - Yellow: `1.0 + 13.889 / (2 x 3.05) = 1.0 + 13.889 / 6.1 = 1.0 + 2.277 = 3.277`, so **3.28 s**.
  - All-red: `(20 + 6.1) / 13.889 = 26.1 / 13.889 = 1.879`, so **1.88 s**.
- Left turn, v = 30 / 3.6 = 8.333 m/s:
  - Yellow: `1.0 + 8.333 / 6.1 = 2.366`, which is below the 3 s minimum, so **3.0 s**.
  - All-red: `(15 + 6.1) / 8.333 = 2.53 s`.
- The SUMO env runs in 1 s steps, so it uses `ceil(3.28) = 4 s` yellow and `ceil(1.88) = 2 s` all-red (section 19).

**Limits.**
- These are design values for a level 50 km/h approach. Real 85th-percentile speeds and grades must be measured per site.
- The cap of 6 s for all-red is a practical bound, not part of the ITE formula.

---

### 11. Webster optimal cycle and green split

**What it is.** Webster (1958) derived the cycle length that approximately minimises average delay at a fixed-time signal:

`C0 = (1.5 L + 5) / (1 - Y)`

- `L` = total lost time per cycle (start-up plus clearance) in seconds.
- `y_i = q_i / s_i` is the *flow ratio* of phase i: arrival flow divided by saturation flow (the discharge rate of a queue during green).
- `Y = sum of the critical y_i`.

Effective green is then shared in proportion to y: `g_i = (y_i / Y)(C0 - L)`. The *degree of saturation* `x_i = y_i C / g_i` says how full the green is. Above 1, the queue grows without bound.

**Why OptiFlow needs it.** It turns measured PCU flows into a recommended cycle and green split (Studio 02, `plan_from_counts`, `src/inference/analyze_video.py:202`).

**How this code does it** (`src/decision/webster.py`, constants from `src/config.py:88-93`).
- `s = lanes x 1900 PCU/h` (`Approach.saturation_flow`, `src/decision/intersection.py:22-25`).
- `L = 4.0 s x number of phases` (`Intersection.total_lost_time`).
- `MIN_GREEN = 7`, `MAX_GREEN = 90`, `MIN_CYCLE = 40`, `MAX_CYCLE = 120`.
- `webster_cycle` (`webster.py:22-42`): if `Y >= 1`, return `MAX_CYCLE` and set the oversaturated flag. Otherwise compute `C0` and clamp it to [40, 120].
- `feasible_cycle` (`webster.py:91-98`): `C = max(min(C, L + n x 90), L + n x 7)`. Minimum green wins over the maximum cycle.
- `allocate_greens` (`webster.py:45-88`) is **bounded water-filling**. It finds a scale k such that `sum_i clamp(k x y_i, 7, 90) = C - L`, using bisection (200 iterations).
  - Phases that would fall below 7 s are pinned at 7, phases above 90 are pinned at 90, and the rest share the remainder in proportion to y.
  - The docstring explains that the older one-shot clamp broke the limits.
  - Textbook versus code: the textbook `g_i = (y_i/Y)(C - L)` is what you get whenever no bound binds.
- `degrees_of_saturation`: `x_i = y_i x C / g_i` (`webster.py:101-104`).
- In the app, these are called by the three-regime optimiser (section 13), not by `optimize` directly.

**Worked example** (4-way preset: 2 lanes per approach, so s = 3800 PCU/h; 2 phases, so L = 8 s). Flows: N 600, S 400, E 300, W 500 PCU/h.
- Critical flows (section 14): P1 = max(600, 400) = 600, so y1 = 600/3800 = 0.1579. P2 = max(300, 500) = 500, so y2 = 0.1316.
- Y = 0.2895.
- `C0 = (1.5 x 8 + 5) / (1 - 0.2895) = 17 / 0.7105 = 23.9 s`. Clamped to **C = 40 s**. Feasibility check: 8 + 2x7 = 22 is at most 40, which is at most 8 + 2x90 = 188, so 40 stands.
- Available green = 40 - 8 = 32 s. g1 = 32 x 0.1579/0.2895 = **17.45 s**, g2 = **14.55 s**. These match the code output.
- x1 = 0.1579 x 40 / 17.45 = 0.362 and x2 = 0.1316 x 40 / 14.55 = 0.362. A proportional split equalises x.

**Limits.**
- 1900 PCU/h/lane is a textbook value. `config.py:87` itself notes that SUMO measures roughly 868-953 veh/h/lane for its intersection, and the SUMO single-lane discharge calibration gave 2118 (section 6).
- Webster assumes random arrivals and an undersaturated, isolated junction. Near Y = 1 the formula blows up (hence section 13).
- The greens are *effective* greens. Displayed green differs by lost time and yellow conventions.

---

### 12. Delay model (Webster three-term with time-dependent overflow)

**What it is.** A formula for the average delay per vehicle at a signal approach. Webster's version has three terms:
- **Uniform delay** `d1`: waiting caused by the red with perfectly even arrivals.
- **Overflow (random) delay** `d2`: extra waiting because arrivals are random.
- An empirical **correction** `d3`.

Webster's `d2 = x^2 / (2q(1 - x))` goes to infinity at x = 1. The *time-dependent* form (Kimber-Hollis, used in the HCM) stays finite for any x over a stated analysis period T.

**Why OptiFlow needs it.** Studio 02 reports a predicted delay for the fixed plan versus the optimised plan (`DelayComparison`).

**How this code does it** (`src/decision/delay.py:66-102`, `webster_delay`). Definitions: `lambda = g/C`, `q` and `s` in PCU/s, `x = q / (lambda s)`.
- `d1 = C (1 - lambda)^2 / (2 (1 - min(1, xc) lambda))`, with `xc = min(x, X_CAP)` and `X_CAP = 0.98`.
- `d2 = xc^2 / (2 q (1 - xc))` while x is at most 0.98.
- If `x > 0.98` (`delay.py:89-95`):
  - `d2` is evaluated at the cap, using the flow `q_cap = 0.98 lambda s` that gives x = 0.98. The comment notes that using the real q made delay *fall* as x grew.
  - It then adds `d2_td(x) - d2_td(0.98)`, where `d2_td(x) = 900 T [(x - 1) + sqrt((x - 1)^2 + 4x/(cT))]`, with `T = 0.25 h` and `c = lambda x saturation` in veh/h.
  - So delay is continuous at the cap and keeps rising.
- `d3 = -0.65 (C/q^2)^(1/3) x^(2 + 5 lambda)`, applied only when not oversaturated.
- Result: `max(0, d1 + d2 + d3)`.
- Intersection average: a flow-weighted mean over phases (`_average_delay`, `delay.py:105-136`). Reduction % = `(fixed - opt) / fixed x 100`.

**Worked example** (phase P1 from section 11: C = 40, g = 17.45, q = 600 PCU/h, s = 3800).
- lambda = 0.4364. q = 0.1667/s. s = 1.0556/s. x = 0.1667 / (0.4364 x 1.0556) = 0.362.
- `d1 = 40 x (0.5636)^2 / (2 x (1 - 0.362 x 0.4364)) = 12.71 / 1.684 = 7.55 s`.
- `d2 = 0.131 / (2 x 0.1667 x 0.638) = 0.62 s`.
- `d3 = -0.65 x (40 / 0.02778)^(1/3) x 0.362^4.18 = -0.65 x 11.29 x 0.0143 = -0.10 s`.
- **d = 8.06 s/veh**. This matches the code output.
- Under the preset's fixed plan (C = 100, g = 46) the same flow gives 17.75 s.
- The whole 4-way example's model-predicted average falls from 17.48 s to 8.89 s (49 %). That is a *model calculation* on example flows, not a measured result.

**Limits.**
- It is a deterministic model estimate, not a measurement. The SUMO results (section 24) are the real test.
- Pinning `d1` at `xc` and splicing two overflow forms is a project choice, not standard Webster. It is reasonable, but say so.

---

### 13. Three-regime optimiser

**What it is.** A wrapper around Webster that changes behaviour as the junction nears capacity. Plain Webster gives huge or negative cycles as Y approaches 1.

**Why OptiFlow needs it.** `baseline.evaluate` (`src/decision/baseline.py:23`) calls `DualRegimeOptimizer().optimize(...)`, so every Studio 02 plan comes from here.

**How this code does it** (`src/decision/dual_regime.py`). Thresholds: `regime1_threshold = 0.85`, `regime2_threshold = 0.95` (lines 63-64).
1. **Y < 0.85 (Undersaturated):** Webster cycle `C0`, clamped to [40, 120].
2. **0.85 <= Y < 0.95 (Near-capacity):** the same Webster cycle computation, clamped to the maximum cycle.
3. **Y >= 0.95 (Oversaturated):** cycle fixed at `MAX_CYCLE = 120 s`, which gives the smallest lost-time fraction and the highest capacity.

In all three regimes the code then applies `feasible_cycle`, then bounded `allocate_greens` with weights y (proportional split, which equalises x as shown in section 11), then computes the oversaturation flag and x. The result is a `DualRegimePlan` with `regime`, `bottleneck_phase` (largest y) and a text rationale. `metered_phases` is always `[]`.

**Worked example.**
- Flows N 1800, S 1500, E 1700, W 1600 PCU/h. y1 = 1800/3800 = 0.474, y2 = 1700/3800 = 0.447. Y = 0.921, which is the near-capacity regime.
- `C0 = 17 / (1 - 0.921) = 215 s`, clamped to **120 s**.
- Greens: (120 - 8) = 112 s split 57.6 / 54.4 s.
- x1 = 0.474 x 120 / 57.6 = 0.987. Not oversaturated, but very close.

**Limits / inconsistencies.**
- Regimes 1 and 2 run identical code. Only the label differs.
- The class is named "Dual Regime" but has three regimes. The regime-3 label "Anti-Spillback Bottleneck Gating" describes metering that the docstring says was **removed** (an 18 s metering of non-bottleneck phases made plans worse than fixed time).
- The regime-2 comment says the cycle is "clamped to C_max". That is true only when `C0 > 120`. For 2 phases at Y = 0.85, `C0 = 17 / 0.15 = 113 s`, which is not clamped.

---

### 14. Critical flow for phases that serve several approaches

**What it is.** When one phase gives green to two approaches at once (North and South), the phase must be long enough for the *busier* one relative to its capacity. Webster uses that **critical** flow ratio, not the sum.

**Why OptiFlow needs it.** The presets have phases like P1 = North + South (`configs/intersections/fourway_crossroad.json`).

**How this code does it.**
- `Phase.all_approaches = (approach, *also)` (`src/decision/intersection.py:29-39`). The JSON field `"approaches": [...]` is loaded at `intersection.py:92-100`.
- `flows_by_phase` (`src/analysis/flow.py:22-44`): for each served approach a, compute `q_a / s_a`. The phase flow is `max(ratio) x s_primary`, so that `flow / s(primary)` equals the critical ratio. The rest of the code can then keep using one saturation flow per phase.

**Worked example.** North 600 PCU/h with 2 lanes (s = 3800); South 400 PCU/h with 1 lane (s = 1900).
- Ratios: 0.158 and 0.211. **South is critical**, even though North carries more traffic.
- Phase flow = 0.211 x 3800 (North is primary) = 800 PCU/h. So y = 800 / 3800 = 0.211.

**Limits.**
- Delay (section 12) is then computed for the primary approach with the critical flow. It is a phase-level, not approach-level, delay.
- Turning movements and lane-by-lane criticality are not modelled.

---

### 15. Fail-safe watchdog

**What it is.** A supervisor that detects a broken camera feed (no frames, a frozen picture, a covered lens, a corrupt frame). It switches the signal to a safe *pre-timed* plan. When the feed is healthy again it hands control back, always through yellow and all-red.

**Why OptiFlow needs it.** An adaptive controller fed garbage can starve an approach or hold a green forever. Real controllers must fail to a known safe plan.

**How this code does it** (`src/decision/fail_safe.py`, `NEMAFailSafeWatchdog`, line 63). Defaults (lines 66-74): `timeout_s = 2.0`, `min_variance = 5.0`, `recovery_window_s = 3.0`, `fallback_green_s = 25.0`, yellow 3.28, all-red 1.88, `frozen_after_s = 3.0`.
- `feed_heartbeat(t, frame)` (line 99):
  - An empty or zero-sized frame gives FRAME_CORRUPT.
  - **Frozen-frame detection:** a signature is taken from every 8th pixel (`frame[::8, ::8]`). If it is byte-identical for at least 3 s, that gives FRAME_FROZEN. Real video always has sensor noise, so identical bytes mean a stalled decoder (lines 111-126).
  - Pixel variance below 5 gives LENS_OCCLUDED (a black or covered lens).
  - Otherwise the heartbeat is recorded as healthy.
- `evaluate(t)` (line 159):
  - In NORMAL, more than 2.0 s since the last heartbeat gives FEED_TIMEOUT, which activates the fail-safe.
  - In FAILSAFE, it returns to NORMAL only after at least 3.0 s of continuous healthy frames. Silence resets the healthy timer, which stops "flapping" (lines 163-166).
- `step_fallback` (line 208): a fixed cycle of green 25 s, yellow, all-red, then the next phase.
  - **Safe handover:** at the start of an episode it continues from the adaptive controller's phase, aspect and elapsed time (lines 223-232). A green is never replaced by a different green without clearance.
- `FailSafeSupervisor` (line 306) routes each tick to the actuator or the fallback. On recovery it calls `actuator.adopt_state(...)` so the actuator continues from the fallback's state.

**Worked example.**
- P1 turned green at t = 38 s. At t = 50.0 s the last good frame arrives. At t = 52.1 s, 2.1 s have passed (more than 2.0): FEED_TIMEOUT.
- The fallback continues P1 green from the actuator's last elapsed time (about 14 s by then). It does not restart the green. P1 ends at 25 s of green, which is t of about 63.
- Yellow until about 66.3 s, all-red until about 68.2 s, then P2 green for 25 s.
- Frames resume at t = 70 s. At t = 73 s (3 s healthy) the state is NORMAL again, and the actuator adopts the fallback's current state.

**Limits.**
- The `DEGRADED` health state is defined (line 39) but never set.
- Variance below 5 catches black or uniform frames, but not a partly blocked lens or heavy rain.
- The fallback ignores the configured fixed plan (`fixed_plan` in the JSON). It always uses 25 s greens.

---

### 16. Emergency-vehicle preemption

**What it is.** When an ambulance, fire engine or police car approaches, the controller safely ends the conflicting green and gives the emergency vehicle's corridor green. It holds that green until the vehicle has passed, then returns to normal control.

**Why OptiFlow needs it.** It is a standard feature of real signal controllers. It is used by the live policy (section 21), the NEMA studio and corridor coordination.

**How this code does it** (`src/analysis/preemption.py`).

*Detection gating* (`EmergencyPreemptionDetector`, line 67; defaults lines 70-75):
- The class must be an emergency class (`EMERGENCY_CLASSES`, line 21), matched on whole words (`is_emergency_class`, line 94). For example "fire hydrant" does not match.
- A frame *qualifies* if distance to the stop line is at most **80 m** and, when speed is known, speed is at least **12 km/h** (line 156).
- Confirmation needs **3 consecutive qualifying frames** (line 172).
- Distance comes from IPM (`distance_to_stopline_meters`). The default is 30 m if there is no IPM.
- ETA = `dist / max(1, v)`. If speed is unknown, 8.33 m/s (30 km/h) is assumed (line 153).
- A track missing for at least `lost_grace_s = 1.0 s` is purged. If it had an active request, the request moves to `cleared_requests`, meaning the vehicle passed (lines 192-198).

*Coordinator state machine* (`PreemptionCoordinator`, line 203):
- Defaults: yellow 3.28 (never below 3.0, the MUTCD rule; line 214), all-red 1.88, `post_passage_hold_s = 2.0`, `max_preempt_duration_s = 45`.
- `trigger_preemption` (line 231): the approach maps to the target phase (N/S = 0, E/W = 1).
  - If the target is already GREEN, go to **PREEMPTING** (hold it).
  - Otherwise go to **CLEARING**. If a yellow or all-red is already running, it continues from where it is (lines 259-268).
- `step(dt)` (line 285):
  - CLEARING shows YELLOW while time served is below 3.28 s, then ALL_RED while below 3.28 + 1.88 = 5.16 s, then switches to PREEMPTING.
  - PREEMPTING times out to RECOVERING after 45 s. `vehicle_passed()` ends it early.
  - RECOVERING holds for 2 s, then returns to IDLE.
  - Comparing the time served *before* the tick (line 294) ensures the whole 3.28 s yellow is shown.

**Worked example** (1 s ticks).
- An ambulance is seen on East at 60 m and 40 km/h in frames 1, 2 and 3, so it is confirmed. ETA = 60 / 11.1 = 5.4 s.
- At that moment N-S is green, so the state becomes CLEARING:
  - ticks 1-4 (served 0, 1, 2, 3 s, all below 3.28): YELLOW;
  - ticks 5-6 (served 4 and 5 s, below 5.16): ALL_RED;
  - tick 7: E-W green (PREEMPTING).
- The ambulance disappears for 1 s. The request is cleared, `vehicle_passed()` is called, and the state is RECOVERING. After 2 s it is IDLE.

**Limits.**
- **The deployed detector cannot see emergency vehicles.** Its 7 classes contain no ambulance, fire or police class (`src/config.py:43-51`), and `master_thesis_pdf.py:713` admits this. Preemption fires only from injected or simulated detections or a manual trigger.
- If speed is unknown, the 12 km/h gate is skipped, so a parked "ambulance" box within 80 m would still confirm.
- The 2-phase mapping (N/S or E/W) ignores turning movements.

---

### 17. Red-light violation detection

**What it is.** A violation is recorded when a tracked vehicle's ground-contact point crosses the stop line while its approach shows RED.

**Why OptiFlow needs it.** Enforcement and audit evidence (Studio 06). Each event is saved with a stamped photo and logged in SQLite.

**How this code does it** (`src/analysis/violations.py`).
- Stop lines: `stoplines_from_rois` (line 63) takes, for each lane polygon with 4 or more points, the two vertices with the **largest y** (lowest on screen) as the stop line. This assumes traffic moves *down* the image toward the camera.
- `RedLightViolationDetector.update` (line 115):
  - For each track, form a segment from the previous anchor (bottom-centre) to the current one.
  - If the approach aspect is `"RED"` and that segment intersects the stop-line segment (`line_segments_intersect`, the classic counter-clockwise orientation test, lines 28-34), record a violation.
  - Each track is cited at most once (`_violated_tracks`).
  - The evidence JPEG is saved to `data/violations/` (`_capture_evidence`, line 216).
  - The violation is logged through `log_violation` (section 25).
- Approaches missing from the aspect map default to `"GREEN"`, so no violation is recorded for them.

**Worked example.**
- The stop line runs from (300, 400) to (500, 400). A car's anchor moves from (410, 395) to (412, 408) between frames, and the approach is RED.
- Orientation test: the two anchor points lie on opposite sides of the stop line, and the stop-line endpoints lie on opposite sides of the motion segment. So the segments intersect, and it is a violation.

**Limits.**
- No direction check: crossing the line in either direction counts.
- `speed_tolerance_km_h = 5.0` (line 95) is stored but never used. The docstring says "speed enforcement", but no speed rule exists.
- The auto stop line is wrong for approaches that move up or sideways in the image. Draw stop lines manually for those.

---

### 18. NEMA TS2 dual-ring 8-phase controller

**What it is.** NEMA (US National Electrical Manufacturers Association) TS2 is the standard North American controller logic.
- Eight vehicle phases: 4 protected left turns and 4 throughs.
- The phases are arranged in **two rings**. Each ring is a sequence that runs one phase at a time. The two rings run in parallel.
- A **barrier** splits the cycle into a major-street stage and a minor-street stage. Neither ring may cross the barrier until *both* rings have finished their clearances. That guarantees no north-south movement ever runs with an east-west movement.

**Why OptiFlow needs it.** Studio 05 (NEMA 8-phase) and the corridor (section 23) use it. It is the realistic model for junctions with protected lefts.

**How this code does it** (`src/decision/nema_dual_ring.py`).
- Phases (line 44): 1 SB-left, 2 NB-through, 3 WB-left, 4 EB-through, 5 NB-left, 6 SB-through, 7 EB-left, 8 WB-through.
- Ring 1 = {1, 2 | 3, 4}. Ring 2 = {5, 6 | 7, 8}. The barrier falls after 2/6 and after 4/8 (lines 71-89). This follows the usual convention that the "even = through, odd = left" pair across the rings is compatible.
- Legal concurrent pairs (line 92): stage 1 {(1,5), (1,6), (2,5), (2,6)} and stage 2 {(3,7), (3,8), (4,7), (4,8)}.
- `step()` asserts that two simultaneous greens are compatible (lines 279-283). That is a hard safety check.
- Default timings (line 125):
  - Lefts: min 5 s, max 25 s (phases 1 and 5) or 20 s (phases 3 and 7); yellow 3.0 s, all-red 2.53 s.
  - Throughs: min 7 s, max 60 s (phases 2 and 6) or 45 s (phases 4 and 8); yellow 3.28 s, all-red 1.88 s.
  - Vehicle extension (gap) is 2.5 s.
- Per ring (`_update_ring1`, line 310): from GREEN, go to YELLOW_CHANGE if `(headway > 2.5 s and elapsed >= min green and the next phase in this ring has a call)` or `elapsed >= max green`. Then go to ALL_RED_CLEARANCE, then:
  - if the phase is a barrier phase (2, 4, 6, 8), go to **RED_HOLD** and wait for the partner ring;
  - otherwise go to the next phase's GREEN.
- **RED_HOLD** (line 61) means "this ring is red and parked at the barrier (or at a preemption target), waiting".
- When both rings are in RED_HOLD at barrier phases, `_cross_barrier` (line 411) starts the other stage with its left turns (3 and 7, or 1 and 5).
- Preemption (`_handle_preemption_step`, line 427): both rings are driven through yellow and all-red to the target phase and its partner (for example 6 with 2), then both turn green together. `_rehome_parked_rings` (line 395) frees a ring left parked after preemption, preventing a permanent all-red.

**Worked example** (stage 1, start at phases 2 and 6 green).
- Phase 2 gaps out at 18 s and phase 3 has a call. Ring 1 goes: yellow 3.28 s, then all-red 1.88 s, then RED_HOLD (phase 2 is a barrier phase) at about 23.2 s.
- Phase 6 is still busy and maxes out at 60 s, then yellow and all-red. Ring 2 reaches RED_HOLD at about 65.2 s.
- Both are at the barrier, so the controller crosses: phases 3 and 7 (EB/WB lefts) go green.
- Ring 1 waited about 42 s at red. That is the price of the barrier.

**Limits / differences from the textbook.**
- Gap-out requires a call on *the next phase in the same ring* only. A real controller considers any conflicting call.
- There is no phase skipping: an idle left-turn phase still gets its minimum green.
- Max-out is timed from the start of green, not from the first conflicting call. This differs from section 9's actuator.
- Max green 60 s here versus `config.MAX_GREEN = 90 s` elsewhere.

---

## D. Simulation, learning and evaluation

### 19. SUMO micro-simulation environment

**What it is.** SUMO is an open-source *microscopic* traffic simulator. Every vehicle is modelled individually with a car-following model. *TraCI* is its control API: Python can step the simulation and set signal states. OptiFlow wraps it as a *Gymnasium environment*, the standard reinforcement-learning interface (`reset`, `step(action) -> observation, reward, done`).

**Why OptiFlow needs it.** Real signals cannot be experimented on. SUMO is the test bed for all controller comparisons (section 24) and for PPO training (section 20).

**How this code does it.**

*Network* (`src/sumo/network.py`):
- A 4-arm junction with arms 200 m long. Each arm has 2 lanes at 13.89 m/s (50 km/h).
- Lane 0 goes straight, lane 1 turns left.
- A single static traffic light.

*Demand* (`_routes_xml`, `network.py:81-99`): each approach's hourly volume is split 50/50 into straight and left. Each half is a **Bernoulli** flow: one trial per simulated second with `p = (veh/h / 2) / 3600` (line 94). The SUMO `--seed` then gives a genuinely different arrival pattern for every seed. Default demand is N 1600, S 1400, E 900, W 800 veh/h (line 30).

*Environment* (`src/sumo/env.py`, `SumoIntersectionEnv`):
- Defaults: `duration = 1200 s`, decision step `delta_time = 5 s`, `min_green = 10 s`.
- Clearance (`env.py:99-105`): **yellow = ceil(3.28) = 4 s**, **all-red = ceil(1.88) = 2 s**. They are rounded up because SUMO runs in 1 s steps and the intervals must never be shorter than required.
- Actions: 0 = keep, 1 = switch. A switch is honoured only if `green_elapsed >= min_green` (`env.py:276`).
- A switch runs 4 s yellow + 2 s all-red, then 5 s of the new green. **A switching step is therefore 11 s long.**
- Left turns use permissive `g` (must yield), and throughs use priority `G` (`env.py:152-158`).
- Observation (`env.py:173-190`):
  - **basic (6 features):** 4 halting queues divided by `queue_norm` and clipped to [0, 1], then phase (0 or 1), then `min(1, green_elapsed / 60)`.
  - **rich (12 features):** `log1p(halting) / log1p(500)` for 4 approaches; the same for 4 vehicle counts (moving vehicles too); the same for vehicles waiting to be inserted; phase; elapsed/60; and a can-switch flag (`green_elapsed >= min_green`). Log scaling keeps 60 and 300 waiting vehicles distinguishable, where clipping would show both as 1.
- Rewards (`env.py:206-214`):
  - `queue`: minus the total halting vehicles at step end.
  - `delay`: minus (sum over every simulated second of halting vehicles plus vehicles waiting to enter) / 100. This is the integrand of the evaluation metric.
  - `diff_wait`: the drop in accumulated waiting time / 100.
- Evaluation runs write SUMO `tripinfo` with unfinished and undeparted vehicles included (`env.py:239-242`).

**Worked example.**
- North demand 1600 veh/h gives two flows with p = 800/3600 = **0.2222** each. Expected arrivals per second = 0.444, so 533 vehicles over 1200 s.
- Rich observation: 60 halting vehicles gives log1p(60)/log1p(500) = 4.111 / 6.217 = **0.661**, and 300 gives 5.707 / 6.217 = **0.918**. Under basic mode with `queue_norm = 20`, both would be **1.0**.

**Limits.**
- One stylised junction, cars only, no pedestrians. Results are relative comparisons, not real-world predictions.
- The docstrings say "5 s step", but switch steps last 11 s. Any per-step quantity (reward, `steps`) mixes 5 s and 11 s steps.
- The left turn is permissive. Heavy opposing flow can block it, which affects capacity.

---

### 20. PPO reinforcement learning

**What it is.** Reinforcement learning (RL) trains an *agent* by trial and error to choose actions that maximise future reward. **PPO** (Proximal Policy Optimisation) is an *actor-critic* method:
- The **actor** is a neural network giving action probabilities.
- The **critic** is a network estimating how good a state is (the *value*).

PPO improves the actor using *advantages* (how much better an action did than the critic expected). It **clips** the update so the new policy cannot move too far from the old one in one step:

`L = E[ min( r A, clip(r, 1 - eps, 1 + eps) A ) ]`, where `r = pi_new(a|s) / pi_old(a|s)`.

**Why OptiFlow needs it.** PPO is the learned controller compared against fixed-time and rule-based control (sections 24, 26), and deployed live (section 21).

**How this code does it** (`src/rl/train.py`, `train_ppo`, line 94; stable-baselines3).
- Hyper-parameters (lines 137-152):

  | Parameter | Value | Meaning |
  |---|---|---|
  | `MlpPolicy` | default | small fully-connected actor and critic |
  | `n_steps` | 512 per env | rollout length per environment |
  | `n_envs` | 8 | parallel environments, so 4096 transitions per update |
  | `batch_size` | 256 | minibatch size, so 16 minibatches |
  | `n_epochs` | 10 | passes over each rollout, so 160 gradient steps per update |
  | `learning_rate` | 3e-4 | |
  | `gamma` | 0.99 | discount; horizon about 1/(1 - 0.99) = 100 steps x 5 s, roughly 8 min, as the code comment says |
  | `gae_lambda` | 0.95 | Generalised Advantage Estimation smoothing |
  | `ent_coef` | 0.01 | entropy bonus, which keeps exploring |
  | `clip_range` | 0.2 | the ratio r is kept in [0.8, 1.2] |

  `timesteps` default 500,000; the reward default is `"delay"`.
- **Domain randomisation** (`sample_demand`, lines 36-45): every episode draws a new seed in [10,000, 2^31) and a new demand:
  - 40 %: the default pattern scaled by U(0.5, 1.2);
  - 30 %: each approach U(200, 1800);
  - 30 %: one dominant approach U(1600, 2600), others U(200, 900).
  - Test seeds 42-51 are never seen in training.
- **VecNormalize** (lines 126-131): optional (`--norm-reward`). It scales *rewards* only, by a running estimate of the return's standard deviation. Observations are already in [0, 1] and are not normalised, so the saved policy needs no statistics at run time.
- `EvalCallback` keeps the best checkpoint on validation seeds 1000-1003, alternating normal and stress demand, always scored with the delay reward.
- **Model selection** (`reports/figures/ppo_selection.json`): after the all-red interval was added to the env, three candidates were scored on validation seeds 1000-1009 (mean delay, normal and stress):

  | Candidate | Normal vs fixed | Stress vs fixed |
  |---|---|---|
  | v3_best | +18.5 % worse | 24.3 % better |
  | v3_final | 3.4 % better | 0.2 % worse |
  | v2_current | 0.5 % better | 5.7 % better |

  In that file, positive `change_vs_fixed_pct` means more delay. The rule was "lowest mean change over both scenarios, not worse than Fixed-Time in either". **v2_current was selected.** It is the `PPO v2` with the 12-feature rich observation, evaluated with `queue_norm = 50` (`scripts/evaluate_controllers.py:66-67`).

**Worked example.**
- Suppose the old policy chose "switch" with probability 0.40 and the new one would give 0.60. Then r = 1.5.
- With a positive advantage A = 2, the unclipped term is 1.5 x 2 = 3.0 and the clipped term is 1.2 x 2 = 2.4. The minimum, **2.4**, is used, so the update cannot exploit a large probability jump.

**Limits.**
- On the held-out test seeds, PPO v2 is not better than fixed time under normal demand (section 24).
- The v1 `PPO` model is clearly worse. Present PPO as an honest experiment, not a win.
- The training docstring mentions validation seeds 1000-1003 (EvalCallback). The final choice used 1000-1009 in a separate selection step. Keep the two apart when explaining.

---

### 21. Live policy deployment

**What it is.** Running a policy trained in SUMO on live camera data. The camera must produce the same observation format the network was trained on, and decisions must be made on the same time grid.

**Why OptiFlow needs it.** Studios 04 and 06 run PPO, rule-based, fixed or "dual-regime" control on live or replayed queues.

**How this code does it** (`src/rl/live_policy.py`).
- `assemble_rich_observation` (line 132) rebuilds the **12-feature** vector exactly as `obs_mode = "rich"`:
  - `[log q_N..q_W, log n_N..n_W, log pending, phase, elapsed/60, can_switch]` with `log x = log1p(x)/log1p(500)` (`_LOG_SCALE`, line 111).
  - `pending` is 0 for a camera.
  - Approach keys are matched by first letter (N, S, E, W).
- `_fit_obs` converts a 6-feature vector to 12 if the loaded model needs it (`basic_to_rich`).
- `LivePolicyActuator` (line 277): defaults min green 10 s, max green 60 s, yellow 3.28 s, all-red 1.88 s, `decision_interval_s = 5.0`.
- **5 s decision grid**: PPO is queried after 5, 10, 15 ... s of green, the same grid as the training environment (`delta_time = 5`). Between decisions it holds, as in training, instead of being asked every tick.
- Safety wrapper around every controller (lines 640-667):
  - a switch request before min green is clamped to "hold";
  - a hold past max green is forced to switch;
  - every switch goes through yellow then all-red.
- Preemption (section 16) overrides everything while active.

**Worked example.**
- Camera halted queues: N 6, S 2, E 14, W 3 PCU, with 20 vehicles visible in total.
- Rich features: log1p(6)/6.217 = 0.313, log1p(14)/6.217 = 0.436, and so on.
- At green elapsed 5 s, PPO decides "hold". The next query is at elapsed 10 s.
- At 10 s it says "switch" (min green 10 is met), so yellow 3.28 s, then all-red 1.88 s, then E-W green.

**Limits (training/deployment mismatch).**
- Training used 4 s / 2 s clearances (rounded up), with no maximum green. Live uses 3.28 s / 1.88 s plus a 60 s maximum green.
- Training counted halting *vehicles*. Live feeds halted *PCU*.
- *(Fixed on 2026-12-04 after this review: the live grid used to decide at 1, 6, 11 s of green instead of training's 5, 10, 15 s, and two docstrings still said "3 s / 1 s" and "6D".)*
- The live `"dual_regime"` controller (lines 367-410) is a different heuristic from section 13:
  - total queue of at least 25 means gating;
  - non-bottleneck green is capped at 15 s ("anti-spillback metering");
  - otherwise it switches at 40 s ("Webster cycle boundary").
  - That is the metering idea that `dual_regime.py`'s docstring says was removed for making plans worse.

---

### 22. Digital-twin co-simulation

**What it is.** A *digital twin* is a simulation kept in step with the real system. Here, SUMO is advanced in lockstep with video time. Vehicles seen by the camera are *injected* into SUMO, and the simulated queues are compared with the camera's.

**Why OptiFlow needs it.** Studio 04 shows a policy acting on a simulated copy of the junction. It also gives a quantitative "how far apart are camera and simulation" index.

**How this code does it** (`src/sumo/co_simulation.py`, `DigitalTwinSynchronizer`).
- `start()` builds a `SumoIntersectionEnv` with `delta_time = step_size = 1 s`, plus a `VehicleInjector` (`src/sumo/injection.py`).
- `inject(track_id, class_name, approach, turn)` calls `traci.vehicle.add(... depart="now", departLane="best", departSpeed="max")`.
  - The class maps to a SUMO vehicle type (for example a car at 13.89 m/s maximum).
  - A `"random"` turn is 70 % through, 30 % left (`injection.py:348`).
- `step(video_time, camera_queues, action)` (line 141): advance SUMO 1 s at a time until the simulation time reaches the video time, or apply an `env.step(action)`.
- **Divergence MAE** (lines 225-230): `MAE = (1/4) x sum over N, S, E, W of |camera_queue_a - sumo_halting_a|`.

**Worked example.**
- Camera queues N 6.5, S 2.0, E 9.0, W 1.0 (PCU). SUMO halting counts 5, 3, 7, 0.
- MAE = (1.5 + 1.0 + 2.0 + 1.0) / 4 = **1.38**.

**Limits.**
- The MAE subtracts **PCU** (camera) from **vehicle counts** (SUMO). The units differ, so a queue of 2 buses (7 PCU) against 2 SUMO buses gives an MAE contribution of 5 even when the queues match.
- In Studio 04's "Camera Feed" mode, background demand is zero and injection follows a **fixed schedule**: a car on N every 3 steps, a bus on E every 5, a motorcycle on S every 7 (`app/studios/4_RL_Signal_Control.py:184-191`). It is not driven by the camera queues the comment mentions. Describe it as a scripted demo.
- The 70/30 turn split differs from the 50/50 split in the background demand.

---

### 23. Arterial green wave (corridor coordination)

**What it is.** On a street with several signals, a *green wave* times each signal's green so a platoon driving at the design speed meets green at every junction:
- All junctions share a **common cycle** C.
- Each junction j gets an **offset** `theta_j = (d_j / v) mod C`, where `d_j` is its distance from the first junction and v is the progression speed.
- The **bandwidth** is the length of the time window (per cycle) in which a vehicle can leave junction 1 and get through all greens.
- **Robertson's platoon dispersion** models how a tight platoon spreads out as it travels, because drivers choose different speeds.

**Why OptiFlow needs it.** Studio 07 (corridor coordination) and the measured corridor experiment.

**How this code does it.**
- Corridor (`src/sumo/corridor_network.py:44-49`): J1 to J2 = **400 m**, J2 to J3 = **450 m**, progression speed **45 km/h (12.5 m/s)**, common cycle **90 s**, speed limit 50 km/h.
- Arterial green **33 s** (`corridor_coordinator.py:186-188`).
- Offsets (`_calculate_ideal_offsets`, line 203): `theta_j = (cumulative distance / 12.5) mod 90`.
- Bandwidth (`progression_bandwidth_s`, line 229): sample t over one cycle in 0.1 s steps. Count t if `((t + tt_j - theta_j) mod C) < g` for every junction. Efficiency = `bandwidth / C x 100` (line 434).
- Robertson (`RobertsonPlatoonParams`, lines 34-75), with `alpha = 0.35`, `beta = 0.8`:
  - `F = 1 / (1 + alpha beta T)`.
  - Downstream arrivals: `q_d(t) = F q_u(t - beta T) + (1 - F) q_d(t - 1)`.
  - This is the standard TRANSYT form. `predicted_arrivals_on_green_pct` uses it to estimate the share of arrivals that meet green.
- Queue-clearance adjustment (line 267): `t = (queue_m / 5 m) x 1.9 s`, capped at 18 s. It shifts the offset earlier so a standing queue clears before the platoon arrives.
- Experiment (`scripts/run_corridor_experiment.py`): green-wave offsets against "simultaneous" (all 0) and "random" offsets, with Bernoulli arrivals on 10 paired seeds.

**Worked example.**
- Offsets: J1 = 0. J2 = 400 / 12.5 = **32 s**. J3 = 850 / 12.5 = **68 s**. These match `green_wave_offsets_s` in `reports/results_summary.json`.
- With exact offsets every junction's green starts when the platoon front arrives, so the band equals the green: 33 s, and efficiency = 33/90 = 36.7 %.
- Robertson on the J1 to J2 link: T = 32 s, `F = 1 / (1 + 0.35 x 0.8 x 32) = 1 / 9.96 = 0.100`. Lag = round(0.8 x 32) = 26 s.
- Measured (`reports/results_summary.json`, `corridor`, design demand, southbound, green wave vs simultaneous):
  - travel time 244.4 s to 151.3 s, **38.1 % less** (95 % CI of the reduction [90.0, 96.1] s);
  - stops per vehicle 2.81 to 0.96, **65.8 % fewer**.
  - The opposite (northbound) direction also improved, travel time 26.8 % less.

**Limits.**
- One progression speed and one direction is designed. Northbound benefits only through the offsets' symmetry at these spacings.
- `alpha = 0.35`, `beta = 0.8` are literature defaults, not calibrated.
- The coordinator's internal plan uses ITE 3.28/1.88 s clearances and cross green 90 - 33 - 2 x 5.16 = 46.7 s. The code comment says the SUMO network compiles "33+3+6+3 per stage" (line 187). The display model and the simulated plan are not identical.

---

### 24. Evaluation statistics

**What it is.** A fair method for deciding whether controller B beats controller A in simulation:
- **Paired seeds:** run both controllers on the same random traffic (same seed), so the difference is not caused by luck in demand.
- Take the per-seed differences `d_i = A_i - B_i`, and report the mean difference with a **95 % Student-t confidence interval**: `mean(d) +/- t_(0.975, n-1) x sd(d) / sqrt(n)`.
- If the interval excludes 0, the difference is statistically clear.

**Why OptiFlow needs it.** All controller claims (PPO, rule-based, PCU, corridor) rest on this.

**How this code does it.**
- Metric (`src/rl/evaluate.py:51-64`, `trip_delay_metrics`): **mean per-vehicle delay = timeLoss + departDelay** over *all* vehicles in the tripinfo file, including unfinished and never-inserted ones.
  - `timeLoss` is the time lost compared with driving at the desired speed.
  - `departDelay` is the time spent waiting to enter the network.
  - Counting both stops a controller from looking good by holding vehicles outside the network.
- `scripts/evaluate_controllers.py`:
  - Controllers (line 60): Fixed-Time (30 s), Rule-Based, PPO (v1, `queue_norm = 20`), PPO v2 (rich, `queue_norm = 50`).
  - Seeds 42-51, 10 per scenario (line 109).
  - Scenarios: normal (`DEFAULT_DEMAND`) and stress (`N 2400, S 400, E 600, W 300`).
  - `_paired_vs_fixed` (line 81) computes `d = fixed - controller` and the CI with `stats.t.ppf(0.975, n - 1)` (line 92).

**Current numbers** (`reports/figures/rl_comparison.json`, mean delay in s/veh, 10 paired seeds):

| Scenario | Fixed-Time | Rule-Based | PPO (v1) | PPO v2 |
|---|---|---|---|---|
| normal | 240.94 | 249.44 (-3.5 %, CI [-10.7, -6.3] s) | 278.63 (-15.6 %, CI [-39.8, -35.6] s) | 241.97 (-0.4 %, CI [-5.3, +3.2] s) |
| stress | 235.69 | 210.74 (+10.6 %, CI [+19.9, +30.0] s) | 281.13 (-19.3 %, CI [-50.4, -40.5] s) | 221.54 (+6.0 %, CI [+11.3, +17.0] s) |

Positive % means less delay than Fixed-Time. The CIs are for the absolute reduction in seconds. Under normal demand about 630 of about 1565 generated vehicles are still unfinished at 1200 s for every controller. The junction is oversaturated, which is why the delays are large.

**Worked example** (PPO v2, stress).
- The mean reduction is 14.15 s and the CI half-width is 17.03 - 14.15 = 2.88 s.
- With n = 10, `t_(0.975, 9) = 2.262`, so `sd(d) = 2.88 x sqrt(10) / 2.262 = 4.02 s`.
- The interval [11.3, 17.0] excludes 0, so the improvement is statistically clear. Under normal demand the interval [-5.3, +3.2] contains 0: no detectable difference.

**Limits.**
- 10 seeds of one network. The CI covers seed noise, not model or real-world uncertainty.
- Several comparisons are made at once with no multiple-comparison correction.

---

### 25. Persistence and telemetry database

**What it is.** A local SQLite database file that stores queue telemetry, signal decisions, violations and digital-twin logs, so sessions can be reviewed later.

**Why OptiFlow needs it.** It provides an audit trail (why did the light change?) and the history charts. It is the last stage of the pipeline.

**How this code does it** (`src/db/database.py`). The file is `data/traffic_telemetry.db` (`config.TELEMETRY_DB`).
- `init_db` (line 25) sets `PRAGMA journal_mode = WAL` (write-ahead logging, so reads do not block writes) and `synchronous = NORMAL`.
- It creates five tables (lines 35-104):
  - `intersections`;
  - `telemetry_logs` (intersection, timestamp, approach, halted_pcu, flowing_pcu, queue_length_m, phase, aspect);
  - `actuation_events` (from/to phase, aspect, reason, message, waiting_queue_pcu);
  - `violations` (track, class, speed, time, approach, image_path);
  - `digital_twin_logs` (4 camera queues, 4 SUMO queues, divergence_mae, phase, controller, action, reward).
- Composite indexes on `(intersection_id, timestamp)` and `(session_id, timestamp)` (lines 113-127).
- `get_db_connection` (line 136) is a context manager with `sqlite3.Row` rows. `log_telemetry_batch` (line 184) inserts many rows in one transaction with `executemany`.
- `persist_session` (line 512) saves a whole timeline and lets errors propagate.

**Worked example.** A 60 s clip at 25 fps, stride 1, with 4 approaches produces 1500 snapshots x 4 approaches = 6000 `telemetry_logs` rows, written in one batch.

**Limits.**
- `src/inference/analyze_video.py:95` still wraps its automatic logging in `except Exception: pass`. The `persist_session` docstring criticises exactly this pattern. Failures on that path are silent.
- `ActuationEvent.from_phase` equals `to_phase` (`actuator.py:292-300`). On a PHASE_START event both hold the *new* phase, so the database cannot show which phase was left.
- SQLite is single-writer, which is fine for one PC, not for a city.

---

### 26. *(added)* The SUMO baseline controllers: Fixed-Time and Rule-Based

**What it is.** The two non-learning controllers that PPO is compared against.
- A **fixed-time** controller switches after a constant green.
- A **rule-based** (actuated) controller switches when the other direction's queue is clearly longer.

**Why OptiFlow needs it.** Without baselines, "PPO reduced delay" has no meaning. These define section 24's comparisons.

**How this code does it** (`src/rl/controllers.py`).
- `FixedTimeController(green = 30.0)` (line 15): switch when `green_elapsed >= 30`.
- `ActuatedController(min_green = 10, max_green = 50, margin = 2.0)` (lines 30-54):
  - hold while elapsed < 10;
  - switch at 50;
  - otherwise switch if `(other queue) - (current queue) >= 2` halting vehicles, where `ns = q_N + q_S` and `ew = q_E + q_W`.
- Both act on the 5 s grid of the env (section 19), so the actual greens are multiples of 5 s, plus the 11 s switch step.

**Worked example.**
- NS green has run 15 s. Halting: N 4, S 3, E 9, W 2. So ns = 7 and ew = 11, a difference of 4, which is at least 2: **switch**.
- With E 6 instead: ew = 8, a difference of 1, so hold.

**Limits.**
- The SUMO rule-based controller compares halting-vehicle sums only. It has no gap-out or headway logic, unlike `AdaptiveActuator` (section 9), which is used on video.

---

## Glossary

- **Actor-critic:** an RL design with one network choosing actions (actor) and one estimating state value (critic).
- **Advantage:** how much better an action turned out than the critic predicted.
- **All-red clearance:** the interval when every approach shows red, so the junction can empty.
- **Anchor point:** the bottom-centre of a bounding box, used as the vehicle's road-contact point.
- **Approach:** one arm of a junction (North, South, East, West).
- **Bandwidth (green band):** the time window per cycle in which a vehicle can pass all coordinated greens.
- **Barrier (NEMA):** the point where both rings must stop before crossing from major-street to minor-street phases.
- **Bernoulli arrivals:** at most one arrival per second, with probability p, each second independently.
- **Bird's-eye view (BEV):** a top-down image produced by warping with a homography.
- **ByteTrack:** a tracker that associates high-score and then low-score detections to tracks by IoU.
- **Common cycle:** the single cycle length shared by all coordinated signals.
- **Confidence threshold:** the minimum detector score for a box to be kept (0.10 here).
- **Critical flow ratio:** the largest q/s among the approaches served by a phase.
- **Cycle length (C):** the time for the signal to serve every phase once.
- **Degree of saturation (x):** the demand-to-capacity ratio of a phase, `y C / g`.
- **departDelay:** SUMO's time a vehicle waited before it could enter the network.
- **Digital twin:** a simulation kept synchronised with a real system.
- **Dilemma zone:** the stretch where a driver at yellow can neither stop comfortably nor clear in time.
- **DLT (Direct Linear Transform):** solving a homography from point pairs as a linear system.
- **Domain randomisation:** training on varied random conditions so the policy generalises.
- **Effective green (g):** the usable green time after start-up and clearance losses.
- **Flow ratio (y):** arrival flow divided by saturation flow, q/s.
- **Gap-out:** ending a green early because no vehicle arrived within the gap threshold.
- **Gymnasium environment:** the standard Python interface for RL environments (reset/step).
- **Homogeneous coordinates:** writing (u, v) as (u, v, 1) so a perspective mapping becomes a matrix product.
- **Homography (H):** a 3x3 matrix mapping one plane to another (here, image to road).
- **Hungarian algorithm / linear assignment:** optimal one-to-one matching at minimum total cost (solved here by Jonker-Volgenant).
- **Hysteresis:** requiring persistent evidence before changing a state, to avoid flicker.
- **IoU (Intersection over Union):** the overlap area of two boxes divided by their combined area.
- **IPM (inverse perspective mapping):** converting image pixels to flat-ground metres.
- **ITE:** the Institute of Transportation Engineers, source of the clearance formulas.
- **Kalman filter:** a recursive estimator that blends predictions and noisy measurements by their uncertainty.
- **Kalman gain:** the weight given to the new measurement in the update step.
- **Lost time (L):** green time wasted per phase change (start-up plus clearance), 4 s per phase here.
- **MAE:** mean absolute error, the average of absolute differences.
- **mAP@0.5:** mean over classes of average precision, with IoU of at least 0.5 counting as correct.
- **Max-out:** ending a green because it reached its maximum while others wait.
- **Minimum green:** the shortest green ever displayed, for safety.
- **NEMA TS2:** the US standard for signal controller logic (dual ring, 8 phases).
- **NMS (non-maximum suppression):** removing duplicate overlapping detections.
- **Offset:** the delay of a junction's cycle start relative to a reference junction.
- **Paired seeds:** running every controller on identical random traffic, for a fair comparison.
- **PCU (passenger car unit):** a vehicle's road-space equivalent in cars.
- **Phase:** a set of movements that get green together.
- **Phase skipping:** not serving a phase that has no waiting demand.
- **Platoon dispersion (Robertson):** the model of how a group of vehicles spreads out over a link.
- **PPO:** Proximal Policy Optimisation, an RL algorithm with a clipped policy update.
- **Preemption:** overriding normal control to give an emergency vehicle green.
- **RED_HOLD:** a NEMA ring parked at red, waiting for its partner ring at the barrier.
- **Rest in green:** keeping the current green when no other phase has demand.
- **Ring (NEMA):** one of two parallel phase sequences in a dual-ring controller.
- **ROI (region of interest):** a polygon on the image marking one lane.
- **Saturation flow (s):** the queue discharge rate during green (1900 PCU/h/lane here).
- **Saturation headway:** the steady time gap between discharging queued vehicles.
- **Stride:** analyse every Nth video frame.
- **SUMO / TraCI:** the micro-simulator and its Python control interface.
- **Time-dependent overflow delay:** a delay term (Kimber-Hollis/HCM) that stays finite for x of 1 or more over a period T.
- **timeLoss:** SUMO's time lost compared with driving at the desired speed.
- **Track buffer:** how many frames a lost track is kept before deletion (30).
- **Uniform delay:** the delay caused by red time with perfectly regular arrivals.
- **VecNormalize:** a stable-baselines3 wrapper that rescales rewards and/or observations.
- **WAL (write-ahead logging):** a SQLite mode allowing concurrent reads during writes.
- **Webster's method:** the classic formula for cycle length `(1.5L + 5)/(1 - Y)` and proportional greens.
- **Yellow change interval:** the warning interval between green and red, `t_r + v/(2a + 2gG)`.

# Part C. Test report

## C1. What was tested

All tests ran on 4 December 2026, on this laptop's CPU, against the live app at `http://localhost:8597`. A headless
Microsoft Edge browser was driven by Playwright, so every click and upload went through the real user interface. The
scripts are in `docs/manual/tools/`.

| Module | What was done | Result |
|---|---|---|
| Hub | Opened, cold and warm, light and dark theme. | Works. |
| 01 Video Analysis: lanes | Uploaded a custom ROI JSON for the road video. | **Bug fixed** (C3, Y1). Works now. |
| 01: upload | Uploaded a 60 s, 1280x720 MP4. | Works. **Bug fixed:** the calibration panel was missing for uploads (Y2). |
| 01: 4-point calibration | Clicked 4 corners, entered 7.0 m x 35.4 m, saved. | **Bug fixed:** clicks landed in the wrong place (Y3). Points now within the 6-px grid. |
| 01: analysis | Full run, stride 1, 1,800 frames. | Works: about 62 s on CPU, 0 errors. **Bugs fixed:** stale tracker (Y4), double counting (Y12, Y13). |
| 01: result tabs | KPIs, annotated video, timeline, 3D view, all 5 tabs. | Work. Two wording and label fixes (Y7). |
| 01: YouTube URL mode | Fetched and analysed a CC BY clip by URL; retried a URL YouTube had refused. | Works (fetch 10-60 s, analysis 40 s). The previously refused URL now downloads. **Fixed:** intermittent format errors and a 360p cap (Y17). |
| 02 Model Evaluation | All 4 tabs. | Works. The per-class AP chart was empty before an earlier fix (S1). |
| 03 Live CCTV | Used the video file as the "camera": stream, preemption, telemetry tabs, stop. | Works. **Bug fixed:** files were read 2.4x too fast (Y5). |
| 04 Signal Timing Plan | Plan from the measured counts; "How this plan was computed". | Works. **Bug fixed:** its baseline disagreed with Studio 01, and the configured plan was infeasible (Y15). |
| 05 RL Digital Twin | Step and fast-forward SUMO; playground; benchmarks; replay. | Works. **Fixed:** the live PPO decision grid now matches training (Y6). |
| 06 NEMA controller | Fast-forward, step, demand and preemption tab. | Works. |
| 07 Green wave | Time-space diagram, preemption, audit. | Works. |
| Whole app | 8 pages x light/dark, all interactive flows. | 0 exceptions, 0 unexpected errors, no console errors. |
| Test suite | `pytest` | 404 tests pass (C6). |

## C2. Measurements on the road video

**Counts** (60 s, after the fixes in C3):

| Lane | Counted |
|---|---|
| A1 (inbound, kerb side) | 16 cars, 4 trucks, 2 motorcycles |
| A2 (inbound, median side) | 22 cars, 1 truck, 1 "bus" (the white truck the model calls a bus) |
| B1 (outbound) | 18 cars |
| **Approach A** | **46 vehicles, 60.0 PCU** (38 cars, 5 trucks, 1 "bus", 2 motorcycles) |
| **Approach B** | **18 vehicles, 18.0 PCU** |

No hand-made ground truth exists for this video, so the counts were checked by **looking at every vehicle that was
counted as a non-car**:

![Every non-car track (before the fix)](img/50_class_spotcheck.png)

![Each counted non-car, at the moment it was counted (before the fix)](img/51_counted_noncar.png)

The crops show:

- The classification is mostly right: the trucks are trucks.
- But **one blue skip truck was counted five times** (tracks #64, #86, #90, #92, #104).
- **One white truck was counted twice**, once as "bus" (#11) and once as "truck" (#15).

C3 explains the cause and the fix. After the fix, the counted non-cars are the distinct heavy vehicles in the clip,
each once. The white truck is still called a "bus"; that is a detector error, not a counting error.

**Speeds** inside the calibrated 7 m x 35.4 m rectangle:

| Method | Median | Middle half of tracks |
|---|---|---|
| Ground Kalman filter (the app's speed) | 68 km/h | 20 to 86 km/h |
| Crossing time over the 35.4 m rectangle (no Kalman filter) | 96 km/h | 61 to 106 km/h |

The two methods disagree, and 96 km/h is unlikely on an urban arterial. The weak point is the **35.4 m length**. It
rests on an *assumed* dash pattern, and every speed scales with it. The Kalman estimate is also lower because it
starts each track at zero speed and needs time to converge; a fast car crosses the rectangle in about 1.3 s.

**Conclusion:** the pipeline works, but the speed *scale* on this video is unverified. Measuring one real distance on
the road (tape, or a map) would settle it.

**Count accuracy** on the detector's test split (805 images; MAE in vehicles per image):

| Setting | MAE | R² | Bias | Exact count |
|---|---|---|---|---|
| Per-class NMS, confidence 0.25 (previously published) | 0.395 | 0.785 | +0.29 | 74.8 % |
| **Class-agnostic NMS, confidence 0.25 (now published)** | **0.371** | **0.801** | +0.26 | 76.0 % |
| Class-agnostic NMS, confidence 0.10 (the app's tracking threshold) | 0.609 | 0.535 | +0.54 | 69.7 % |

## C3. Bugs this test exposed, and their fixes

Each fix has a regression test that fails on the old code, or a recorded browser check. All are listed in
`FIX_TRACKER.md` (items Y1–Y16).

1. **Custom lane file rescaled wrongly (Y1).** Uploaded 1280x720 lanes were scaled as if drawn at 768x432 (×1.67), and
   the table kept showing the preset. Fixed: the uploaded file is saved and its own resolution is used.
2. **Uploaded videos could not be calibrated (Y2).** The calibration panel appeared only for bundled clips. Fixed.
3. **The calibration click picker was misaligned (Y3).** Streamlit shrank the chart's plot to ~197 px while the
   640-px image was drawn over it, and its theme took 20 px off the height, so clicks mapped to the wrong pixels.
   Fixed: plot size equals image size, no padding or autosize, no theme. Test:
   `test_click_picker_plot_area_is_exactly_the_image`.
4. **The tracker remembered the previous video (Y4).** With `persist=True` and a cached model, ByteTrack never
   reset, so a new video began with the old video's tracks (an ID of 725 on the first frame). On a repeat pass, 20
   fewer boxes were tracked. Fixed: `VehicleDetector.reset_tracking()` before every video and live session. Test:
   `tests/test_tracker_reset.py`.
5. **Large vehicles were double counted (Y12, Y13).**
   - YOLO's NMS was **per class**, so one vehicle could keep a "bus" box *and* a "truck" box. ByteTrack made two
     tracks of them and both were counted. Around big trucks the duplicate boxes also kept producing new IDs (one
     skip truck had 10).
   - The counted class was read from **the single frame** in which the vehicle was counted, but the class flickers
     between frames.
   - Fixed with **class-agnostic NMS**, and with the class decided by a **vote over the whole track, weighted by box
     area**. Near views are larger and more reliable; one far-away truck had been read as a car for 270 frames.
   - Effect on approach A: 56 vehicles / 80 PCU before, 46 vehicles / 60 PCU after. The old pipeline overstated
     this approach's demand by about a third (80 vs 60 PCU).
   - Tests: `test_detector_uses_class_agnostic_nms_by_default`,
     `test_counted_class_is_the_area_weighted_majority_not_the_counting_frame`.
6. **Video files in the live studio played 2.4x too fast (Y5).** Files are now paced at their native fps. Test:
   `test_local_video_file_is_replayed_at_its_native_frame_rate`.
7. **The live PPO decided on a shifted time grid (Y6).** It decided at 1, 6, 11 s of green instead of training's 5,
   10, 15 s. Fixed, with tests.
8. **Inconsistent and infeasible fixed baseline (Y15).** Fixed, and the loader now rejects impossible plans.
9. **Published "synthetic" result was mislabelled (Y16).** The file was really a 2-car video run, published as a
   77.8 % delay reduction. Regenerated from the real synthetic scenario: 35.4 %.
10. **YouTube downloads were flaky and capped at 360p (Y17).** Three configurations are now tried, best quality first.
    Tests: `tests/test_youtube_download.py` (mocked yt-dlp).
11. **The Running / Stop indicator was hidden.** An earlier setting (`toolbarMode = "minimal"`, used to hide the
    Deploy button) also removed Streamlit's busy indicator. Now `"viewer"`: no Deploy, and the indicator is back.
12. **Count accuracy re-measured (Y14)** with the app's NMS, and README, report, 5 PDFs and slides rebuilt from the new
    numbers.

## C4. Still open (your decision or new data needed)

- **Confidence threshold (Y8).** The app tracks at confidence 0.10; the published still-image count accuracy is at 0.25.
  ByteTrack's second matching round relies on low-confidence boxes, so 0.10 is reasonable for *tracking*. But the
  per-image count error at 0.10 is higher (MAE 0.609). Either report both figures, or test a higher threshold on track
  counts before changing it.
- **Emergency vehicles (Y9).** Automatic preemption needs an ambulance, fire-engine or police class in the detector.
  None exists, so preemption is manual.
- **Speed scale (Y10).** It needs one real measured distance (C2).
- **Code-review findings not yet verified (Y11).** They are listed in `FIX_TRACKER.md` and described in Part B where
  each concept is explained. Examples:
  - the "dual-regime" optimiser's first two regimes run the same code;
  - the digital twin's "camera" injection is a fixed schedule;
  - the twin's divergence measure mixes PCU and vehicles.

## C5. Known limitations seen during the test

- **The 2-approach topology** made a two-way road look like an oversaturated junction (A8). Choose the topology that
  matches the real site.
- **YouTube availability varies.** Some videos are refused (HTTP 403) on some days. The downloader now retries with
  other configurations and reports the last error cleanly if all fail.
- **The Live CCTV studio uses the uncalibrated ground plane**, so its km/h values are approximate.
- **Speeds rely on a flat road.** The homography is exact only for points on one flat plane.
- **The white-truck-as-bus error** is a detector limitation. More training images of local trucks would help.

## C6. How to reproduce

```
# 1. start the app on the test port
.venv\Scripts\python.exe -m streamlit run app\streamlit_app.py --server.port 8597

# 2. in another terminal (system Python with Playwright installed)
python docs\manual\tools\manual_walk.py      # walkthrough A1-A13 with screenshots
python docs\manual\tools\yt_walk.py          # YouTube URL mode (A14)

# 3. the automated tests
.venv\Scripts\python.exe -m pytest -q
```
