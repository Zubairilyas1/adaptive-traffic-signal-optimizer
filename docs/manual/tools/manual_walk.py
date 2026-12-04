"""Manual walkthrough with the YouTube road video: screenshot every step.

usage: python manual_walk.py <part>   (part = setup | run)
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PROJ = Path(r"D:/5th Semester/2.AI/Project")
IMG = PROJ / "docs" / "manual" / "img"
IMG.mkdir(parents=True, exist_ok=True)
VIDEO = PROJ / "data" / "youtube" / "road_majek_60s.mp4"
ROIS = PROJ / "data" / "youtube" / "road_majek_rois.json"
FRAME = PROJ / "data" / "youtube" / "road_majek_frame20.png"
BASE = "http://localhost:8597/"
CAL_POINTS = {  # corner -> pixel (1280x720 frame)
    "far-left": (285, 250), "far-right": (492, 250),
    "near-right (stop line)": (470, 560), "near-left (stop line)": (35, 560),
}
log = []


def idle(pg, timeout=900):
    t0 = time.time()
    pg.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=180000)
    while time.time() - t0 < timeout:
        busy = lambda: (pg.locator('[data-testid="stStatusWidget"]').count()
                        + pg.locator('[data-testid="stSkeleton"]').count())
        if busy() == 0:
            time.sleep(2.0)
            if busy() == 0:
                return
        time.sleep(0.5)


def shot(pg, name, locator=None, full=False):
    path = IMG / f"{name}.png"
    if locator is not None:
        locator.scroll_into_view_if_needed(); time.sleep(0.8)
        locator.screenshot(path=str(path))
    else:
        pg.screenshot(path=str(path), full_page=full)
    exc = pg.locator('[data-testid="stException"]').all_inner_texts()
    err = pg.locator('[data-testid="stAlertContentError"]').all_inner_texts()
    log.append({"shot": name, "exceptions": exc, "errors": err})
    print(f"{name:<34} exceptions={len(exc)} errors={len(err)}", flush=True)
    for e in exc + err:
        print("     ", e[:300].replace("\n", " | "))


def expander(pg, title):
    return pg.locator('[data-testid="stExpander"]').filter(has_text=title).first


def select_option(pg, label, option):
    box = pg.locator('[data-testid="stSelectbox"]').filter(has_text=label).first
    box.click(); time.sleep(0.8)
    pg.get_by_role("option", name=option).first.click()
    idle(pg)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto(BASE); idle(pg)
    shot(pg, "01_hub")

    pg.locator('[data-testid="stSidebarNav"] a[href$="/video-analysis"]').first.click(); idle(pg)
    shot(pg, "02_studio01_start")

    # --- lane ROIs from JSON ---
    exp = expander(pg, "Load a custom ROI JSON")
    exp.locator("summary").click(); time.sleep(1)
    exp.locator('input[type="file"]').set_input_files(str(ROIS)); idle(pg)
    pg.get_by_text("Road Topology / Lane Preset").first.scroll_into_view_if_needed(); time.sleep(1)
    shot(pg, "03_roi_table")

    # --- background frame for the ROI preview ---
    bg_input = pg.locator('[data-testid="stFileUploader"]').filter(has_text="Background image").locator('input[type="file"]')
    bg_input.set_input_files(str(FRAME)); idle(pg)
    preview = pg.get_by_text("ROI preview").first
    preview.scroll_into_view_if_needed(); time.sleep(1)
    shot(pg, "04_roi_preview")

    # --- upload the video ---
    pg.mouse.wheel(0, -5000); time.sleep(0.5)
    select_option(pg, "Ingest Mode", "Upload Local Video")
    pg.locator('[data-testid="stFileUploader"]').filter(has_text="Upload Video File").locator('input[type="file"]').set_input_files(str(VIDEO))
    idle(pg)
    shot(pg, "05_video_uploaded")

    # --- ground-plane calibration ---
    cal = expander(pg, "Camera ground-plane calibration")
    cal.locator("summary").click(); time.sleep(1); idle(pg)
    cal.get_by_text("Surveyed 4-point calibration").click(); idle(pg)
    nums = cal.locator('[data-testid="stNumberInput"] input')
    nums.nth(0).fill("7.0"); nums.nth(0).press("Enter"); idle(pg)
    nums.nth(1).fill("35.4"); nums.nth(1).press("Enter"); idle(pg)
    shot(pg, "06_calibration_panel", cal)
    for corner, (x, y) in CAL_POINTS.items():
        cal.get_by_text(corner, exact=True).first.click(); idle(pg)
        chart = cal.locator('[data-testid="stVegaLiteChart"]').first
        chart.scroll_into_view_if_needed(); time.sleep(0.5)
        bb = chart.locator("path.background").first.bounding_box()  # the plot area = the frame
        pg.mouse.click(bb["x"] + x * bb["width"] / 1280, bb["y"] + y * bb["height"] / 720); time.sleep(1.0); idle(pg)
    shot(pg, "07_calibration_points", cal)
    rows = cal.locator('[data-testid="stDataFrame"], [data-testid="stDataEditor"]').first
    shot(pg, "08_calibration_preview", cal.locator('[data-testid="stImage"]').first.locator("xpath=ancestor::div[contains(@class,'stHorizontalBlock')][1]"))
    cal.get_by_role("button", name="Save calibration for this source").click(); idle(pg)
    shot(pg, "09_calibration_saved", cal)

    json.dump(log, open(IMG.parent / "walk_setup_log.json", "w"), indent=1)

    # --- run the analysis ---
    pg.get_by_role("button", name="Execute Video Analysis & Generate Plan").click()
    time.sleep(4)
    shot(pg, "10_running")
    t0 = time.time()
    pg.wait_for_selector("text=Inference & Actuation Complete", timeout=1500000)
    idle(pg)
    print("analysis took about", round(time.time() - t0), "s")
    pg.get_by_text("TOTAL VEHICLES").first.scroll_into_view_if_needed(); time.sleep(1)
    shot(pg, "11_results_kpis")
    pg.get_by_text("Annotated Video with Live HUD").first.scroll_into_view_if_needed(); time.sleep(1)
    shot(pg, "12_results_video_and_timeline")
    q3 = expander(pg, "3D queue view")
    q3.locator("summary").click(); time.sleep(4)
    shot(pg, "13_queue_3d", q3)
    tabs = ["Spatial Queue & Backlog", "Second-by-Second Actuation Log", "Dual-Regime Signal Plan",
            "Red-Light Enforcement & Evidence", "Data Export"]
    for k, t in enumerate(tabs):
        pg.get_by_role("tab", name=t).click(); time.sleep(2.5)
        panel = pg.locator('[role="tabpanel"]:visible').last
        shot(pg, f"{14 + k}_tab_" + t.split()[0].lower().replace("-", ""), panel)
    def nav(slug):
        pg.mouse.wheel(0, -20000); time.sleep(0.3)
        pg.locator(f'[data-testid="stSidebarNav"] a[href$="/{slug}"]').first.click(); idle(pg); time.sleep(1)
        pg.mouse.wheel(0, -20000); time.sleep(0.5)

    def tab(name, shot_name):
        pg.get_by_role("tab", name=name).click(); time.sleep(2.5); idle(pg)
        shot(pg, shot_name, pg.locator('[role="tabpanel"]:visible').last)

    # --- Signal timing plan from the MEASURED counts of this video ---
    nav("signal-plan")
    shot(pg, "20_signal_plan")
    ex = expander(pg, "How this plan was computed")
    ex.locator("summary").click(); time.sleep(2)
    shot(pg, "21_signal_plan_math", ex)

    # --- Model evaluation ---
    nav("model-evaluation")
    shot(pg, "22_model_evaluation")

    # --- Live CCTV with the same video file as the stream source ---
    nav("live-cctv")
    pg.get_by_text("Custom Network RTSP / IP Camera").first.click(); idle(pg)
    url = pg.locator('[data-testid="stTextInput"]').filter(has_text="RTSP Stream URL").locator("input")
    url.fill(str(VIDEO)); url.press("Enter"); idle(pg)
    pg.get_by_role("button", name="Start Stream").click(); time.sleep(15)
    shot(pg, "23_live_cctv_streaming")
    tab("Emergency Vehicle Preemption Dispatcher", "24_live_cctv_preemption")
    tab("8-Phase Telemetry & Metric Queues", "25_live_cctv_telemetry")
    pg.get_by_role("button", name="Stop Stream").click(); idle(pg)

    # --- RL digital twin ---
    nav("rl-digital-twin")
    for _ in range(3):
        pg.get_by_role("button", name="Fast-Forward (5s)").click(); idle(pg); time.sleep(2)
    shot(pg, "26_rl_twin")
    tab("Interactive Policy Playground", "27_rl_playground")
    tab("Empirical Benchmarks", "28_rl_benchmarks")
    pg.get_by_role("tab", name="Side-by-Side Replay").click(); time.sleep(4)
    fr = pg.frame_locator("iframe").last
    fr.locator("#seek").fill("300"); time.sleep(1.5)
    shot(pg, "29_rl_replay", pg.locator('[role="tabpanel"]:visible').last)

    # --- NEMA dual ring ---
    nav("nema-controller")
    pg.get_by_role("button", name="Fast-Forward (10s)").click(); idle(pg)
    shot(pg, "30_nema")
    tab("Demand Simulator & Preemption", "31_nema_demand")

    # --- Corridor green wave ---
    nav("green-wave")
    shot(pg, "32_corridor_tsd")
    tab("Arterial Performance Audit", "33_corridor_audit")

    json.dump(log, open(IMG.parent / "walk_log.json", "w"), indent=1)
    b.close()
