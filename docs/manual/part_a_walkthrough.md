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
