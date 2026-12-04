# OptiFlow Fix Tracker

Single list of every known issue, with its status. **Update this file whenever an item is fixed**: tick it,
add the date and the regression test, and move it to the Done log at the bottom.

Rules for every fix:
- Each fix needs a regression test that fails on the old code.
- Never quote a number that is not in `reports/results_summary.json`. Documents read numbers through
  `src/reports/verified_results.py`.
- After changing results, run `scripts/consolidate_results.py`, then rebuild the documents (commands at the bottom).
- Don't commit unless the owner asks. Commits must not carry Claude attribution.
- Don't run more than about 16 SUMO and torch processes at once (out-of-memory crash).

Status: `[ ]` open · `[~]` in progress · `[x]` done
Sources: the agent reviews of 2026-11-29. Probe scripts are in the session scratchpad
(`backend_logic/`, `backend_video/`, `ux_review_a/`, `ux_review_b/`). They may be gone, so re-probe if needed.

---

## 1. CRITICAL — signal safety (fix first)

- [x] **C1 NEMA permanent all-red after a preemption is released.**
  - Repro: start with P1+P6 green; call preemption phase 7 for 5.3 s, then release. The state ends at `r1=P2/RED_HOLD`, `r2=P7/RED_HOLD` with `rrrrrrrr` forever. Random fuzzing hit it in 7 of 40 seeds.
  - Cause: `src/decision/nema_dual_ring.py`.
    - Preemption parks a ring in RED_HOLD (~L442-457).
    - `_update_ring1/2` (~L315-388) has no RED_HOLD branch.
    - The barrier crossing (~L257-262) needs both rings on barrier phases.
  - Reachable via `live_cctv_worker.clear_preemption()`.
  - Done when: a fuzz test (random calls and preemptions over thousands of seconds) proves the controller always returns to cycling, with no conflicting greens.
- [x] **C2 Yellow snaps back to green in `LivePolicyActuator` preemption.**
  - Repro: request preemption for approach N while phase 0 is in YELLOW; it gives 1 s of yellow, then GREEN.
  - Related: during ALL_RED it cuts all-red to 1 s, or gives red→yellow→red.
  - Cause: `src/analysis/preemption.py:211-215` goes straight to PREEMPTING when `current_phase == target`, ignoring the aspect; `src/rl/live_policy.py:385-388` then sets GREEN.
  - Done when: an interval in progress always completes (yellow, then all-red) before any green.
- [x] **C3 Fail-safe hands green to a different green with no clearance.**
  - Repro: adaptive P3 is GREEN at t=50.0, and at t=50.5 the fallback shows P1 GREEN.
  - Cause: `src/decision/fail_safe.py:180-213` always starts from its own phase index; the app switches instantly (`app/pages/1_Intersection_Analysis.py:292-295`).
  - Also: the fallback timer is never reset between episodes, so P1 gets 0 s of green when the fallback re-enters (`fail_safe.py:189-199`).
  - Done when: entering or leaving the fail-safe always passes through yellow and all-red from the current aspect.

## 2. HIGH — backend correctness

- [x] **H1 Preemption yellow is too short:** 3.00 s instead of the configured 3.28 s.
  - Cause: the timer is compared with `<` after incrementing (`src/analysis/preemption.py:237`, `src/rl/live_policy.py:361`).
- [x] **H2 The SUMO env has no all-red, and yellow is fixed at 3 s.**
  - Cause: `src/sumo/env.py:57` hardcodes `yellow=3.0`, `int()` truncates at ~L265, and it goes from yellow straight to cross green.
  - All RL results so far used no all-red. Fixing this changes the env, so PPO v2 must be retrained and re-evaluated, and the docs updated.
- [x] **H3 The camera watchdog can never fire in the app, and a frozen frame is never detected.**
  - The app loop `continue`s when no frame arrives and feeds the heartbeat before `evaluate` (`1_Intersection_Analysis.py:271-283`).
  - Recovery ignores feed freshness, so it flaps (`fail_safe.py:139-155`).
  - Identical frames stay NORMAL (`fail_safe.py:99-119`).
- [x] **H4 Webster delay falls as oversaturation grows.**
  - Values: x=1.0 → 132.7 s, x=1.5 → 96.6 s, x=5 → 46.2 s.
  - Cause: `src/decision/delay.py:173-176` caps `xc` at 0.98 while `q` keeps growing.
- [x] **H5 Vehicles are double-counted across lanes.** 35% of tracks count in two lanes, and approach totals add them up. This inflated the mnn3 clip to 4,282 PCU/h.
  - Location: `src/analysis/counting.py:47,57`.
  - Done when: each track counts once per approach.
- [x] **H6 Max green of 90 s is exceeded.**
  - Regime 3 gives 94 s (`src/decision/dual_regime.py:146`).
  - Regime 2 gives 91.5 s (`dual_regime.py:106`).
  - Regime 1 gives 90.6 s at Y=0.84 (`src/decision/webster.py:79`).
  - {0.9, 0.01} gives 97.5 s.
  - The residual redistribution can reach 102 s.
- [x] **H7 Regime-3 plans can be worse than the fixed plan.**
  - The minor phase is always 18 s; at a 50/50 split it reaches x=2.47.
  - On mnn3 the "optimised" plan is −36% vs fixed (`dual_regime.py:133`).
  - Also: the cycle drops from 113 to 108 s at Y=0.85, so more demand gives a shorter cycle (`dual_regime.py:345`, with a "90%" comment).
- [x] **H8 The 4-way preset ignores South and West.** Flows come only from N and E.
  - Location: `configs/intersections/fourway_crossroad.json` has 2 phases; also `src/analysis/flow.py:33`. Auto-linked in `app/components/roi_editor.py:91`.
- [x] **H9 The single-road preset crashes the plan** with `lost_time must be positive`.
  - Location: `configs/intersections/single_road.json` sets `lost_time_per_phase` to 0; `webster.py:34` rejects it. Auto-linked in `roi_editor.py:88`.
- [x] **H10 Speeds from the uncalibrated default IPM are unphysical** (up to 411 km/h on parking-lot clips).
  - Location: the default plane in `src/analysis/ipm.py:49-60`.
  - Mitigation exists: the Studio 01 calibration panel.
  - Still to do: a better default (smaller far distance), flag km/h as "approx" in the UI, and sanity-clamp the speeds fed to the actuator.
- [x] **H11 `render_annotated_video` crash** (`KinematicLaneCounter.vehicles` init order).
  - This is the regression introduced 2026-11-29. See the Done log (fixed).

## 3. MEDIUM — backend

- [x] **M1 Counts fall with stride** (4/2/2 at stride 1/2/3). The 3-frame hysteresis counts processed frames rather than time (`src/analysis/roi.py:119`).
- [x] **M2 ROIs are not scaled to the clip resolution.**
  - `scripts/analyze_video.py:103` and `app/components/state.py:40` don't pass dimensions to `load_rois`.
  - A 1280x720 preset on a 768x432 clip silently goes out of frame.
- [x] **M3 Studio 01 telemetry is never saved.** `app/components/video.py:157` uses the nonexistent `intersection.id`, and `except: pass` hides the error.
  - Live mode also claims "logged to SQLite" but never logs (`1_Intersection_Analysis.py:372`).
- [x] **M4 Tests write into the real `data/traffic_telemetry.db`** (55k junk `default_intersection` rows).
  - Location: `tests/test_inference.py` → `_finalise` (`src/inference/analyze_video.py:83`).
  - Fix: redirect the DB in tests and clean out the junk rows (ask the owner before deleting data).
- [x] **M5 Corridor telemetry is invented.** The reported ring state disagrees with the controller in 70% of ticks, and offsets never drive the controllers (`src/decision/corridor_coordinator.py:355-370`).
- [x] **M6 Webster greens break the min/max limits.**
  - 7 phases at y=0.01 give 3.2 s each.
  - 4 phases at C=40 give one phase 3 s.
  - Location: `webster.py:69-79`. The cycle must guarantee n×min_green.
- [x] **M7 The preemption detector ignores its speed and distance thresholds.**
  - A parked ambulance at 500 m is confirmed.
  - `min_consecutive_frames=1` still needs 2 frames.
  - The substring match accepts "fire hydrant".
  - One missed frame cancels an active request.
  - Location: `src/analysis/preemption.py:86,115-178`.
- [x] **M8 PREEMPTING never ends when the vehicle passes**, only on the 45 s timeout (`preemption.py:261-279`).
- [x] **M9 NEMA crosses the barrier during preemption.** It flashes green for 0.1 s, which breaks min-green (`nema_dual_ring.py:257-262`).
- [x] **M10 The oversaturation flag is inconsistent.**
  - `webster.optimize` gives False at Y=0.97, while `DualRegimeOptimizer` gives True from 0.95.
  - Regime 2 reports False even when x>1.
- [x] **M11 `counts_from_frames` uses `max_green=60`** while everything else uses 90 (`analyze_video.py:180`).
  - The max-green timer runs from phase start, not from the conflicting call, so one green lasted 137 s.

## 4. LOW — backend

- [x] **L1 The actuator never skips zero-demand phases.** Backward timestamps leave it stuck in yellow (`actuator.py:117`).
- [x] **L2 `audit_report.py:249-250` raises KeyError** on a partial `violations_summary`.
- [x] **L3 Empty `flow_ratios` crash:** `webster.py:61` and `dual_regime.py:320`.
- [x] **L4 `assemble_observation` turns lowercase approach keys into zeros** (`src/rl/live_policy.py`).
- [x] **L5 `run_on_video(fps=None)` treats frame numbers as seconds** (`app/components/video.py:133`).
- [x] **L6 Very short clips and large strides** raise "Clip duration is zero"; duration is `last_idx/fps` (`analyze_video.py:149`).
- [x] **L7 SUMO episodes overrun the duration** (304 vs 300 s).
- [x] **L8 Suspicion: `ns_green` gives permissive lefts `G` instead of `g`** (`src/sumo/env.py:148`). No collisions seen.

- [x] **L9 Counts still drop at large strides because ByteTrack loses short tracks** (traffic_clip: 4 cars at stride 1, 2 at stride 3,
  even after the M1 time-based hysteresis fix). Consider recommending stride <= 2 in the UI, or warn when stride > 2.

## 5. RL deployment

- [x] **R1 PPO v2 is not deployed to the live policy.**
  - The live policy loads `models/ppo_traffic.zip` (v1, 6 basic features).
  - v2 needs `obs_mode="rich"` (12 log-scaled features; insertion backlog = 0 live).
  - Make `LivePPOController` detect a 12-dim observation space.
  - The live loop steps every 1 s, but the agent was trained with 5 s decisions and 10 s min green; match these.
- [x] **R2 After H2 (all-red in the env):** retrain and re-select on validation seeds 1000-1009, then re-evaluate on test seeds 42-51.

## 6. HIGH — frontend

- [x] **F1 Primary buttons render as nested boxes, and "Start Stream" has no label.** The `button[kind="primary"] *` selector is at `app/components/theme.py:411-417`.
- [x] **F2 The sidebar model selector does nothing.** It writes `active_weights_path`, but the pages read `detector_weights` (`app/streamlit_app.py:60-65`).
- [x] **F3 The corridor time-space diagram fails in dark mode.**
  - Cause: `grid_col="rgba(...)"` is invalid for matplotlib (`app/pages/7_Corridor_Coordination.py:199`). Use a tuple.
- [x] **F4 The corridor spacing sliders do nothing.** The coordinator is not rebuilt on `d12_m`/`d23_m` (`7_...py:93-98`).
- [x] **F5 The corridor diagram disagrees with the model.**
  - It draws green as `C*0.45` (40.5 s) instead of `arterial_green_s=33`, plus a `bandwidth*0.75` fudge.
  - Location: `7_...py:209,256`. Draw it from `progression_bandwidth_s()`.
- [x] **F6 Hardcoded or invented numbers on screen:**
  - Hub "+21.7% mAP vs COCO" (`streamlit_app.py:101`, and 324-325, which also says "validation split"); use `detection_fair` +0.204.
  - Hub KPIs "1.0s Loop / 3 Modes / 850m Span / 3 Intersections" (`:107-127`).
  - Card tags "0.944 mAP / 805 Images / <28ms Latency" (`:172,186,200`; the latency is unmeasured).
  - "OptiFlow Core v2.4" (`:69`).
  - Studio 01: "Wasted Green Saved" adds 8.5 s per gap-out (`app/components/charts.py:199-207`, `1_...py:466-470`).
  - Studio 01 static status chips (`1_...py:72-75`).
  - Studio 01 fixed baseline cycle of 90 s (`1_...py:434`) vs the editable value in Studio 02.
  - Studio 03: "805 imgs" and "+3 Non-COCO" (`3_...py:271,324,330`).
  - Studio 04: "1.0 Hz" / "0.00s drift" / an always-on SYNCHRONIZED badge (`4_...py:250-256`).
  - Studio 04: the PPO fallback heuristic is still labelled "PPO Neural Network predicts" (`4_...py:536`, `live_policy.py:148-157`).
  - Studio 06: "Zero Socket Lag" and "<30ms Clamped Freshness" (`6_...py:188,195`).
  - Studio 07: "12.5 m/s Design Speed" (`7_...py:138`), "10 paired seeds" (`:160,168`), "+20.0s/+42.5s" (`:349-351`), and "14 PAGES · CERTIFIED PDF" / "12-question" (`:449-452`).
- [x] **F7 The mobile layout overflows sideways at 390 px.** `theme.py` has no `@media` rules, and the simulator iframe is fixed at 720 px (`streamlit_app.py:146`).
- [x] **F8 Studio 04 starts SUMO on page load** (15 s, no spinner). Changing demand does nothing until Reset (`4_...py:224-226,107`).
- [x] **F9 Studio 04 reloads the PPO zip on every rerun.** Use `@st.cache_resource` (`4_...py:535`).
- [x] **F10 Studio 06 has no live refresh.** The user must click Poll. Use `@st.fragment(run_every=0.5)` (`6_...py:244-302`).
- [x] **F11 The theme-wipe animation fires on every checkbox click** (`theme.py:89-90`).

## 7. MEDIUM / LOW — frontend

- [x] **F12 `st.success`/`st.warning` before `st.rerun()` are never seen.** Use `st.toast`.
  - Locations: `4_...py:158`; `5_...py:311,318`; `6_...py:128,171,318,333`; `7_...py:338,344`.
- [x] **F13 Dark widgets on the light theme, and the reverse.**
  - Altair theme fixed at `#0d1424` (`charts.py:27-65`).
  - `4_...py:295,450`; `6_...py:378`.
  - Selectboxes, dataframes and uploaders are black in light mode.
  - Unselected radios look selected.
  - The theme toggle is hard to see.
- [x] **F14 The "Deploy" button is still visible.** The `.stDeployButton` selector is stale (`theme.py:408`).
- [x] **F15 The Studio 02 saturation table mixes `""` into a float column**, so ArrowInvalid is logged on every render (`app/utils.py:99`).
- [x] **F16 The static traffic-light widget** always shows P1 green (`app/components/cards.py:124`).
- [x] **F17 The Studio 01 delay delta shows red for an improvement.** Use `delta_color="inverse"` (`1_...py:564`).
- [x] **F18 Studio 01 has no empty state when there are no ROIs** (`:99-100`), and no progress bar for batch runs (`:402`).
- [x] **F19 The ingest radio wraps over 3 rows** (`1_...py:106`); use a selectbox or segmented control.
- [x] **F20 No glossary or tooltips** for PCU, IPM, Y, gap-out, NEMA, θ*, the TLS string or the `P2_NB_THROUGH` enum names.
- [x] **F21 The Studio 02 demo button should say "synthetic"** (`2_...py:66`).
- [x] **F22 Studio 04's empty timeline shows "0.000000" axes**; the spawn buttons give no visible result; queue labels are inconsistent (`4_...py:378,241-263,315/327`).
- [x] **F23 The Studio 05 headway default differs** between the Step path and the Demand tab, 2.0 vs 1.8 (`5_...py:203-205,263`). Also, the raw decision-log DataFrame is hard to follow (`:240`).
- [x] **F24 Studio 06's standby frame has BGR/RGB colours swapped** (`6_...py:61-72`).
- [x] **F25 Studio 07 uses relative `Path("reports/...")`**; use `config.ROOT` (`7_...py:389,457`). It also builds the thesis PDF synchronously inside the page render.
- [x] **F26 The hub mermaid diagram renders as a code block** (`streamlit_app.py:385-397`).
- [x] **F27 The sidebar shows raw page filenames when opened by URL.** Check `client.showSidebarNavigation=false`.
- [x] **F28 Unused imports:** `render_theme_toggle` in every page, and `log_*` in Studio 01.
- [x] **F29 The Studio 04 benchmark tab** doesn't show the run date or seeds, and the audit block hides itself if "PPO" is absent (`4_...py:649`).
- [x] **F30 Studio 04 re-implements the Fixed-Time and Rule-Based logic inline.** Import it from `src/rl/controllers.py` (`4_...py:461,497,500`).

## 8. POLISH — ideas, best value first

- [x] **P1 Side-by-side SUMO replay** (Fixed / Rule-Based / PPO v2): record vehicle x/y with TraCI for one seed each and play them back with the home-page JS renderer via `st.iframe`. About 2-3 days.
- [x] **P2 Animated NEMA ring-and-barrier diagram** with a playhead, in Studio 05. About 1 day.
- [x] **P3 Animated Plotly time-space (green-wave) diagram** with draggable offsets, in Studio 07. About 1 day.
- [x] **P4 Bird's-eye-view warp** next to the Studio 01 calibration panel (`cv2.warpPerspective`), with a metre grid. About 0.5 day.
- [x] **P5 Animated Webster phase ring** and an interactive formula with `st.latex` and live values, in Studio 02. About 0.5 day.
- [x] **P6 Play/pause auto-stepping** in Studios 04, 05 and 07 (`st.fragment(run_every=1)`), plus live gauges with Plotly `go.Indicator`. About 0.5 day.
- [x] **P7 3D queue view** with pydeck `ColumnLayer` (queue height per approach). About 1 day.
- [~] **P8 Click-to-draw ROI editor** with `streamlit-drawable-canvas`. About 1 day.
- [x] **P9 Interactive per-class mAP and PR charts** in place of the static PNGs, in Studio 03. About 0.5 day.

---

## 9. Found while testing with real YouTube videos (2026-12-04)

Fixed (see Done log Y1-Y7). Still open, need the user's decision or new data:

- [ ] **Y8 Count accuracy is published at conf 0.25, the app runs at 0.10.** Measured on the 805 test images with
  class-agnostic NMS: conf 0.25 -> MAE 0.371, R2 0.801 (published); conf 0.10 -> MAE 0.609, R2 0.535, bias +0.54.
  Options: report both, or raise the app threshold (ByteTrack's second stage relies on low-score boxes, so test the
  effect on track counts first). `reports/figures/metrics_count.json` was left unchanged.
- [ ] **Y9 Emergency preemption cannot trigger from video:** none of the 7 detector classes is an ambulance /
  fire engine / police car (`src/analysis/preemption.py` class list vs `src/config.py` TARGET_CLASS_NAMES). Needs
  labelled data; until then preemption is manual (Studio 06 / NEMA studio buttons).
- [ ] **Y10 Speed scale on the road video is unvalidated.** Calibration length 35.4 m came from an assumed dash
  period (12 m). Kalman median 68 km/h, crossing-time median 96 km/h over the same rectangle: the length is probably
  too long, and the Kalman speed lags on short tracks. Measure a real distance on site to validate.
- [ ] **Y11 Code-review findings not yet verified** (from the concept write-up, `docs/manual`): dual_regime regimes 1
  and 2 run the same code and regime 3 never meters a phase; live "dual_regime" controller is a different heuristic
  (15 s metering, 40 s boundary); Studio 04 "camera" injection is a fixed schedule; twin divergence MAE mixes PCU and
  vehicles; violation detector ignores `speed_tolerance_km_h`; kinematic halted-PCU double counts overlapping lanes;
  fail-safe `DEGRADED` state never set and fallback ignores `fixed_plan`; NEMA max-out timed from green start and
  no phase skipping; actuator dilemma-zone rule only changes the label.

## Done log (newest first)

| Date | Item | What was done | Test |
|---|---|---|---|
| 2026-12-04 | Y18 | toolbarMode "minimal" (F14) also hid Streamlit's Running/Stop indicator: users could not see a long analysis was busy. Now "viewer": Deploy never shown (checked every 0.25 s during load), indicator present during a run | Playwright probe |
| 2026-12-04 | Y17 | YouTube ingest failed intermittently ('Requested format is not available' in the app while the same call worked from the CLI) and was capped at 360p by a forced android client. src/data/youtube.py now tries 3 configurations (best <=720p mp4 first) and raises the last error only if all fail; clips now arrive at 1280x720 | tests/test_youtube_download.py (mocked yt-dlp: fallback + all-fail) |
| 2026-12-04 | Y12 | Double counting of large vehicles: per-class NMS kept 'bus'+'truck' boxes on one vehicle and ByteTrack kept spawning new IDs (one skip truck = 10 IDs, counted 5x). Class-agnostic NMS in every detector call and in count_accuracy.py. Road video approach A: 56 veh / 80 PCU -> 46 veh / 60 PCU | tests/test_counting_dedup.py::test_detector_uses_class_agnostic_nms_by_default; counted-track crops docs/manual/img/51_counted_noncar.png |
| 2026-12-04 | Y13 | Counted class came from the single counting frame (flickers car/truck/bus); now area-weighted majority over the whole track | tests/test_counting_dedup.py::test_counted_class_is_the_area_weighted_majority_not_the_counting_frame |
| 2026-12-04 | Y14 | Published count accuracy re-measured with the app's NMS (agnostic, conf 0.25): MAE 0.395 -> 0.371, R2 0.785 -> 0.801; README, report.md, 5 PDFs, slides rebuilt | scripts/count_accuracy.py; PDF text scan |
| 2026-12-04 | Y15 | default.json fixed plan was infeasible (42+42 s green + 8 s lost > 90 s); now 41/41 and the loader rejects infeasible plans. Signal Plan page now uses the configured plan like Studio 01 (both showed different 'fixed baseline delay' for the same counts: 677.59 vs 703.21) | tests/test_signal_timing_bounds.py::test_every_configured_fixed_plan_fits_its_cycle; screenshots 16/20 agree |
| 2026-12-04 | Y16 | analysis_synthetic.json was a mislabelled 2-car video run published as 'Delay reduction 77.8%'; regenerated with --synthetic (35.4%) and street_clip separately | scripts/analyze_video.py --synthetic; results_summary.md |
| 2026-12-04 | Y1 | Custom ROI JSON upload was ignored for scaling: the preset path was returned, so 1280x720 lanes were rescaled as if drawn at 768x432 (x1.67), and the table kept showing the preset. Upload is now saved and its own path returned | Playwright walkthrough (table + preview show uploaded lanes, no rescale caption) |
| 2026-12-04 | Y2 | Uploaded videos could not be calibrated (calibration panel only for bundled clips): upload is resolved to a file before the panel | Playwright walkthrough |
| 2026-12-04 | Y3 | Click picker mapped clicks to wrong pixels (Vega shrank plot to ~197 px while the image stayed 640 px; Streamlit theme took 20 px off the height; marker layers added axes). Fixed size, padding 0, autosize none, theme=None, axis=None on all layers; picker_chart() extracted | tests/test_ipm_survey.py::test_click_picker_plot_area_is_exactly_the_image; browser probe: clicks within the 6 px grid |
| 2026-12-04 | Y4 | ByteTrack state persisted across videos/passes (persist=True + cached model): the next video started with the previous tracks (id:725 on frame 1; 20 fewer tracked boxes on a repeat pass). VehicleDetector.reset_tracking() before every video/live session | tests/test_tracker_reset.py (fails without the fix) |
| 2026-12-04 | Y5 | Live CCTV with a video file decoded as fast as possible (71 fps for 30 fps, 94% dropped, speeds 2.4x too high): file sources are now replayed at their native fps | tests/test_rtsp_stream.py::test_local_video_file_is_replayed_at_its_native_frame_rate (fails without the fix); browser: 27 fps capture |
| 2026-12-04 | Y6 | Live PPO decision grid aligned with training (5, 10, 15 s of green, was 1, 6, 11 s); stale '3 s / 1 s' and '6D' docstrings fixed | tests/test_live_policy.py (grid tests updated) |
| 2026-12-04 | Y7 | Studio 01: empty actuation-log message blamed 'minimum green' (it is max green not reached); 3D queue labels offset with background | Playwright walkthrough screenshots |
| 2026-12-04 | S1 | Studio 02 per-class AP chart drew no bars: field 'AP@0.5' contains '.', which Vega-Lite reads as nested access; renamed to AP50. 'None' cell -> 'not evaluated' | tests/test_app_pages.py::test_altair_field_names_have_no_dots |
| 2026-12-04 | S2 | Expanders rendered as nested double boxes (wrapper, details and summary all bordered); only <details> draws the box now, both themes | Playwright light/dark screenshots |
| 2026-12-04 | S3 | Dark mode: Streamlit 1.5x selectbox DOM (no data-baseweb) -> new selectors; chevron fill square removed; uploader button; canvas tables inverted; off-state toggle track visible | Playwright dark screenshots Studio 01 / NEMA |
| 2026-12-04 | S4 | Studio 04: twin timeline only plotted N/E camera series -> all 4, colour = approach, dash = source; benchmark KPI cards truncated -> short value + significance verdict from the CI; playground shows the 12-feature vector PPO v2 actually uses | Playwright flow run; AppTest render |
| 2026-12-04 | S5 | Studio 06: KPI row froze at the Start click -> own st.fragment(run_every=1); Start/Stop labels were truncated side by side -> stacked with icons | Playwright stream test (frames differ) |
| 2026-12-04 | S6 | Studio 05 (NEMA): ring sequence chips broke mid-label -> non-breaking HTML chips; STAGE ACTIVE / BARRIER LOCKED badges unreadable on light theme -> theme-aware text colour | Playwright light/dark screenshots |
| 2026-12-04 | S7 | Studio 01 approach table dropped approaches with zero vehicles; hub corridor KPI truncated ('-38% travel ti...') -> '-38%' + explanatory delta | Playwright flow run (full video analysis) |
| 2026-12-04 | S8 | Full sweep: 8 pages x light/dark, and flows (video analysis, demo plan, twin step/FF, NEMA step/FF, all tabs): 0 exceptions, 0 st.error, only Streamlit's harmless /<page>/_stcore 404 probes | scratchpad pw_sweep.py / pw_flows.py |
| 2026-12-03 | P1 | Side-by-side SUMO replay: src/sumo/replay.py recorder, scripts/record_replays.py, app/components/replay.py canvas player, Studio 04 tab; recorded stress seed 42, 600 s | tests/test_replay.py; Playwright screenshot of the tab |
| 2026-12-03 | F27 | Renamed app/pages -> app/studios: the pages/ dir made the first session after a server start run in legacy MPA mode (Page not found + file names) | tests/test_app_pages.py::test_no_legacy_pages_directory_next_to_the_entrypoint; Playwright cold-start: 0 dialogs |
| 2026-12-03 | F14 | client.toolbarMode=minimal hides Deploy in every page state (CSS alone flashed during long loads) | Playwright screenshots: no Deploy button |
| 2026-12-03 | F13 | Dark-mode CSS for Streamlit 1.5x selectbox/multiselect DOM (div:has(> input)), listbox, uploader button, canvas-drawn tables inverted; light base theme in config | Playwright dark-mode screenshots Studio 01 |
| 2026-12-03 | F11 | Theme wipe only on the theme toggle | Playwright: checkbox click in dark mode shows no wipe overlay |
| 2026-12-03 | F10 | Studio 06 viewport fragment run_every=0.5 and KPI row fragment run_every=1.0 (KPIs used to freeze at the Start click) | Playwright: two frames 4 s apart differ without any click |
| 2026-12-03 | F7 | Mobile CSS; no sideways overflow at 390 px | Playwright 390x844: scrollWidth == innerWidth on hub and Studio 04 |
| 2026-12-03 | F1 | Primary buttons render as one solid labelled button; Studio 06 Start/Stop stacked full-width with icons (labels were truncated side by side) | Playwright screenshots: Studio 01 Execute button, Studio 06 sidebar |
| 2026-12-03 | R2 | Retrained in env with ITE all-red (runs/ppo_v3, 200k). Validation 1000-1009: v3_best -2.9%, v3_final -1.6%, existing v2 -3.1% mean and never worse than Fixed -> kept v2 (reports/figures/ppo_selection.json). Test 42-51: v2 +0.4% n.s. normal, -6.0% stress (CI [11.3,17.0] s); README/report/5 PDFs/slides rebuilt | evaluate_controllers --episodes 10; PDF text scan: no stale 4.5/7.4/14.3 |
| 2026-12-03 | F6 | All listed invented numbers removed or computed from result files/config (hub KPIs from verified_results, measured wasted-green, fixed plan from config, PPO fallback label, corridor length from ArterialCorridorConfig) | grep of all F6 strings: none left; AppTest renders of all 7 pages without exceptions |
| 2026-12-03 | F12 | Action feedback before st.rerun() uses st.toast (survives the rerun) in Studios 04-07 | grep: no st.success/warning/error/info directly before st.rerun() except persistent status banners |
| 2026-12-03 | F24 | Standby frame colours are RGB as st.image expects (cyan title, slate background); comment corrected | code review: st.image default channels=RGB |
| 2026-12-03 | F2 | Sidebar selector writes detector_weights (read by Studio 01) | tests/test_app_pages.py::test_sidebar_model_selector_sets_the_detector_used_by_the_studios |
| 2026-12-03 | F30 | Playground uses FixedTimeController/ActuatedController from src/rl/controllers.py via a SimpleNamespace env | AppTest render, no exceptions |
| 2026-12-03 | F29 | Benchmark tab shows run date (file mtime), test seeds, duration and metric; audit uses newest of PPO v2/PPO | AppTest caption: 'Run 2026-11-29 17:48 · test seeds 42-51 ...' |
| 2026-12-03 | F9 | PPO controller cached with st.cache_resource | AppTest: rerun 1.0 s vs 11.7 s first render |
| 2026-12-03 | F8 | Studio 04 creates no SUMO process on page load (twin_sync None until Start); demand change restarts the twin | AppTest: twin_sync is None after first render |
| 2026-12-03 | R1 | Live policy loads ppo_traffic_v2 (12-dim rich obs, auto-detected), assemble_rich_observation matches env, PPO queried on 5 s grid restarting each green; Studio 04 shows version | tests/test_live_policy.py (4 new) |
| 2026-12-03 | P7 | pydeck 3D queue towers (height=queue m, colour=PCU) in Studio 01 expander; roads as 8 m polygons | screenshot scratchpad/q3d.png |
| 2026-12-03 | P3 | Studio 07 'Try your own offsets' panel: per-junction offset sliders with live bandwidth + predicted arrivals-on-green vs the green wave, Apply/Reset to the diagram and simulation (e.g. J2=0 s: bandwidth 33 -> 1 s) | AppTest: slider + apply |
| 2026-12-03 | P2 | Studio 05 ring-and-barrier SVG: 2 rings x 4 phases, barrier, active phases coloured by interval; animates with auto-play | AppTest render + screenshot |
| 2026-12-03 | P6 | app/components/autoplay.py (st.fragment run_every): auto-play toggle in Studio 07 (corridor) and Studio 05 (NEMA, shared _nema_step). Studio 04 left manual: each tick runs SUMO | AppTest renders + step buttons; live ticking needs a browser |
| 2026-12-03 | P9 | Studio 03 interactive per-class AP@0.5 chart, fine-tuned vs COCO, from the metrics JSON (tooltips, theme-aware) | AppTest render |
| 2026-12-03 | P5 | Studio 02 'How this plan was computed' panel: Webster Y, C0, C and each green written out with the clip's own numbers (st.latex); fixed baseline greens now (C - L)/n | AppTest render with synthetic demo counts |
| 2026-12-03 | P4 | Calibration panel shows a bird's-eye warp of the calibrated road with a 5 m grid next to the camera preview | `tests/test_ipm_survey.py::test_birds_eye_view_has_metric_size` |
| 2026-12-03 | F16 | Signal widget no longer fakes a live state (phase 1 'Active Green'); shows green per cycle plus a to-scale cycle bar of greens and clearance | AppTest render of Studio 02 with demo counts |
| 2026-12-03 | F22 | Studio 04: timeline shows a hint until 2 points exist; spawn toasts say the vehicle enters at the next step; all queue labels 'Q: n veh' | AppTest render (after training) |
| 2026-12-03 | F23 | Studio 05: one headway default (1.8 s) set once at page start; decision log shows step, readable ring states, action and reason instead of raw fields | AppTest render (after training) |
| 2026-12-03 | F20 | Sidebar glossary on every page (PCU, y/Y, x, Webster, IPM, gap/max-out, clearance, NEMA, offset, mAP, MAE/R²); Studio 05 shows 'Northbound through' instead of P2_NB_THROUGH | AppTest render |
| 2026-12-03 | F28 | Removed 37 unused imports across 7 pages (AST-based; _bootstrap side-effect imports kept); pyflakes clean of unused imports / undefined names | pyflakes + AppTest renders |
| 2026-12-03 | F26 | Hub architecture diagram rendered with st.graphviz_chart (offline); unwired saturation calibrator removed from the pipeline drawing | AppTest render of hub |
| 2026-12-03 | L9 | Studio 01 warns when stride > 2 (ByteTrack drops short tracks) | code review |
| 2026-12-03 | F18 | Studio 01 explains the missing-ROI case instead of a blank stop; batch analysis shows a progress bar (run_on_video progress callback) | `tests/test_clip_timing.py::test_run_on_video_reports_progress` |
| 2026-12-03 | F19 | Ingest mode is a selectbox instead of a 6-option horizontal radio | rendered later |
| 2026-12-03 | F21 | Studio 02 demo button reads 'Load synthetic demo counts (not measured data)' | code review |
| 2026-12-03 | F17 | Adaptive delay metric uses delta_color=inverse and a signed delta (a worse plan no longer shows as '-' either) | code review; rendered later |
| 2026-12-03 | F15 | AVERAGE row uses None instead of "" in the float column | `tests/test_delay_table.py` |
| 2026-12-03 | F25 | Studio 07 uses config.ROOT paths; thesis build wrapped in a spinner | AppTest render |
| 2026-12-03 | F5 | Time-space diagram draws the coordinator's own plan (33 s arterial green, ITE yellow, all-red) and the computed bandwidth (no 0.45 / 0.75 factors) | AppTest render |
| 2026-12-03 | F4 | Coordinator rebuilt when cycle, speed OR either spacing changes | AppTest: J1->J2 400->600 m moves J2 offset 32->48 s |
| 2026-12-03 | F3 | Dark-mode grid colour is an RGBA tuple (CSS rgba() string crashed matplotlib) | AppTest render of Studio 07 in light + dark: no diagram error |
| 2026-12-03 | L8 | Left-turn links (lane 1, opposed) are permissive 'g' instead of priority 'G' | `tests/test_rl_training_env.py::test_switch_has_ite_yellow_then_all_red_and_permissive_lefts` |
| 2026-12-03 | L7 | Last env step is shortened so episodes end at the configured duration | `tests/test_rl_training_env.py::test_episode_ends_exactly_at_duration` |
| 2026-12-03 | H2 | SUMO env yellow/all-red from clearance.py rounded up to whole sim seconds (4 s / 2 s), all-red phase after every yellow; Studio 04 + digital twin use the same defaults. PPO retrained on it (see R2) | `tests/test_rl_training_env.py::test_switch_has_ite_yellow_then_all_red_and_permissive_lefts` |
| 2026-12-03 | L6 | Clip duration = (last_idx + 1)/fps; a clip with no analysed frames raises a clear 'shorter than the stride' error | `tests/test_clip_timing.py` |
| 2026-12-03 | L5 | run_on_video probes the clip fps when none is given | `tests/test_clip_timing.py::test_run_on_video_probes_fps_when_missing` |
| 2026-12-03 | L4 | assemble_observation maps keys by first letter, case-insensitive (n/North/NORTH all work) | `tests/test_live_policy.py::test_observation_accepts_any_key_spelling` |
| 2026-12-03 | L2 | Audit PDF renders partial violation records with n/a instead of KeyError | `tests/test_audit_report.py::test_audit_pdf_tolerates_partial_violation_records` |
| 2026-12-03 | L1 | Actuator skips phases with no call (NEMA phase skipping) and re-anchors the interval when timestamps go backwards | `tests/test_actuator.py::test_phases_without_demand_are_skipped`, `::test_backward_timestamp_does_not_freeze_the_controller` |
| 2026-12-03 | M11 | Actuator max timer runs from the first conflicting call (NEMA), reset when the call clears; counts_from_frames uses config max green (was 60 s) | `tests/test_actuator.py::test_max_timer_starts_at_the_first_conflicting_call` |
| 2026-12-03 | M8 | Detector reports cleared_requests when the vehicle has gone; PreemptionCoordinator.vehicle_passed() ends the hold early (a clearance in progress still completes) | `tests/test_preemption_detector.py::test_vehicle_passed_*` |
| 2026-12-03 | M7 | Whole-word class matching (no 'fire hydrant'); frames only count when within max distance and (if known) above min approach speed; min_consecutive_frames exact; 1 s grace before a missing track cancels | `tests/test_preemption_detector.py` |
| 2026-12-03 | M5 | Corridor telemetry reports the coordinated pre-timed plan from the offsets (arterial green, ITE yellow, all-red, cross green...), i.e. what the SUMO experiment measured; during preemption it reports the NEMA controller's real state, synced to the plan first | `tests/test_corridor_coordinator.py::test_reported_signal_follows_the_coordinated_plan_with_clearances`, `::test_preemption_reports_the_controllers_real_state` |
| 2026-12-03 | M2 | fit_rois_to_frame()/roi_source_size(): CLI scales ROIs to the video size; Studio 01 batch scales to the clip (with a caption) and live mode re-fits ROIs, counter, violation detector and HUD on the first frame | `tests/test_roi_fit.py` |
| 2026-12-03 | M3 | New src/db/database.persist_session(); batch path uses intersection.name (was nonexistent .id swallowed by except:pass) and logs failures; live mode now really saves and reports row counts | `tests/test_persist_session.py` |
| 2026-12-03 | M4 | tests/conftest.py autouse fixture redirects config.TELEMETRY_DB to tmp (real DB row count unchanged across a full run). Existing junk rows NOT deleted - owner to decide | full suite + row-count check |
| 2026-12-03 | H10 | Default plane 30 m (was 50 m); far-edge extrapolation clipped; >60 m/s jumps restart the Kalman filter; uncalibrated speeds labelled approx. traffic_clip: max 411 -> 114 km/h, p50 86 -> 44 km/h (true ~15-20: needs calibration panel) | `tests/test_ipm_survey.py::test_far_edge_extrapolation_is_clipped`, `::test_track_jump_does_not_create_absurd_speed` |
| 2026-12-03 | M1 | ZoneTracker also confirms after 2 sightings spanning 0.2 s of real time, so counts no longer drop with stride | `tests/test_counting_dedup.py::test_count_does_not_depend_on_stride` |
| 2026-12-03 | H5 | LaneCounter counts each track once (first confirmed lane); lane changes / overlapping ROIs no longer inflate approach totals | `tests/test_counting_dedup.py::test_lane_change_is_counted_once` |
| 2026-12-03 | H9 | single_road lost time 4 s; loader rejects non-positive lost time with a clear message | `tests/test_signal_timing_bounds.py::test_every_preset_produces_a_plan` |
| 2026-12-03 | H8 | Phases can serve several approaches (JSON 'approaches'); flow = critical approach's ratio; fourway preset P1=N+S, P2=E+W; actuator counts all served approaches as active | `tests/test_signal_timing_bounds.py::test_fourway_preset_uses_all_four_approaches` |
| 2026-12-03 | L3 | Empty flow_ratios raise a clear ValueError instead of ZeroDivisionError/IndexError | `tests/test_signal_timing_bounds.py`::test_empty_flow_ratios_raise_clear_error |
| 2026-12-03 | M10 | Single definition is_oversaturated(): Y>=1 or any phase x>=1, used by webster.optimize and DualRegimeOptimizer | `tests/test_signal_timing_bounds.py`::test_oversaturation_flag_agrees_between_optimisers |
| 2026-12-03 | M6 | feasible_cycle() lengthens the cycle to fit n x min_green; allocation never pushes a phase under min green | `tests/test_signal_timing_bounds.py`::test_many_phases_keep_min_green |
| 2026-12-03 | H7 | Regime 2 uses the Webster cycle clamped to C_max (continuous, never shrinks); regime 3 = C_max with equal-saturation split instead of 18 s metering (old plan was worse than fixed) | `tests/test_signal_timing_bounds.py`::test_oversaturated_plan_not_worse_than_fixed_on_balanced_demand, ::test_cycle_never_shrinks_as_demand_grows |
| 2026-12-03 | H6 | New allocate_greens(): exact bounded water-filling (bisection on the scale factor), used by Webster and all three regimes; greens always in [7, 90] and sum to C-L | `tests/test_signal_timing_bounds.py` (limits + 3000-case property test) |
| 2026-12-03 | H4 | Above x=0.98 delay continues with the increase of the time-dependent (Kimber-Hollis/HCM) overflow term; continuous and monotone | `tests/test_signal_timing_bounds.py`::test_delay_never_decreases_as_saturation_grows |
| 2026-12-03 | H3 | Studio 01 evaluates the watchdog even when no frame arrives; recovery requires fresh heartbeats; identical frames for 3 s -> FRAME_FROZEN fail-safe | `tests/test_failsafe_handover.py` (silence + frozen-frame tests) |
| 2026-12-03 | C3 | New FailSafeSupervisor: fallback continues from the adaptive phase/aspect/elapsed, actuator.adopt_state() on recovery; fallback timer reset per episode; Studio 01 uses it | `tests/test_failsafe_handover.py` (old app logic: 4/4 scenarios jumped green P2->P1) |
| 2026-12-03 | H1 | Clearance timer compares time served before the tick; live policy uses the coordinator's clearing aspect (yellow now >= 3.28 s at dt 1/0.5/0.1) | `tests/test_preemption_clearance.py::test_preemption_shows_full_ite_yellow_and_all_red` |
| 2026-12-03 | C2 | Preemption coordinator takes the current aspect + elapsed time; a yellow/all-red in progress is always completed before any green (no yellow->green snap-back, no red->yellow) | `tests/test_preemption_clearance.py::test_no_illegal_transition_whenever_preemption_starts` (80 cases; 15 failed on old code) |
| 2026-12-03 | M9 | No barrier crossing while a preemption is active (removed the 0.1 s green flash) | `tests/test_nema_preemption_fuzz.py::test_random_preemptions_keep_safety_and_liveness` |
| 2026-12-03 | C1 | Preemption re-targets a ring already in RED_HOLD; after release parked rings are re-homed to their barrier phase, so cycling resumes (was permanent all-red) | `tests/test_nema_preemption_fuzz.py` (repro + 40-seed fuzz) |
| 2026-11-29 | H11 | `KinematicLaneCounter` init order fixed (crash in `render_annotated_video`) | `tests/test_ipm_survey.py::test_frame_size_in_constructor_does_not_crash` |
| 2026-11-29 | RL eval | Evaluator uses a private SUMO folder per run and fails on empty runs; tripinfo `write-undeparted` adds never-inserted vehicles | `tests/test_rl_training_env.py::test_tripinfo_counts_vehicles_that_never_entered` |
| 2026-11-29 | RL | PPO v2 retrained (delay reward, rich log obs, γ 0.99, reward norm, domain randomisation), selected on validation seeds. Test: −4.5% normal / −7.4% stress vs Fixed-Time, both significant | `tests/test_rl_training_env.py` |
| 2026-11-29 | Studio 01 | Camera calibration panel (`app/components/ipm_editor.py`, `IPMTransformer.from_survey`); default IPM scaled to the real frame size | `tests/test_ipm_survey.py` |
| 2026-11-29 | PCU | SUMO calibration of effective PCU and the naive/literature/calibrated experiment (literature PCU +24.6% delay) | `tests/test_pcu_experiment.py` |
| 2026-11-29 | Docs | `src/reports/verified_results.py` is the single source of numbers; all 5 PDF generators, slides, README and report.md are data-driven; fake claims removed; Unicode fonts; real TOC pages | — |
| 2026-11-29 | UI | Studio 03 shows the fair mAP and SUMO PCU tabs; `use_container_width`, `components.html` and `st.pyplot` deprecations fixed | AppTest render of all pages |
| 2026-11-29 | Phase A-C | Actuator max-out before the dilemma zone; NEMA preemption uses configured clearance; ITE clearance module; CV Kalman ground speed; corridor measured in SUMO; count R² 0.785; audit PDF without fake defaults | `tests/test_actuator.py`, `test_nema_dual_ring.py`, `test_clearance.py`, `test_kalman.py`, `test_corridor_coordinator.py`, `test_audit_report.py` |

## Useful commands

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider          # full suite
.venv\Scripts\python.exe scripts\evaluate_controllers.py --episodes 10
.venv\Scripts\python.exe scripts\consolidate_results.py             # -> reports/results_summary.json
# rebuild documents
.venv\Scripts\python.exe -m src.reports.generate_final_project_report
.venv\Scripts\python.exe -m src.reports.generate_algorithmic_defense_pdf
.venv\Scripts\python.exe -m src.reports.generate_live_demo_walkthrough_pdf
.venv\Scripts\python.exe -m src.reports.generate_non_toy_defense_whitepaper
.venv\Scripts\python.exe -m src.reports.master_thesis_pdf
.venv\Scripts\python.exe scripts\build_slides_pptx.py
```
