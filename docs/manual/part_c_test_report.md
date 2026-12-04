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
