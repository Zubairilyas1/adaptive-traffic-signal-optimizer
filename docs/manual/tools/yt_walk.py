"""In-app YouTube ingest test: fetch a CC-BY clip by URL, analyse it; then a blocked URL."""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

IMG = Path(r"D:/5th Semester/2.AI/Project/docs/manual/img")
GOOD = "https://www.youtube.com/watch?v=9iz9N4aKgrU"   # "Monitoring CCTV Street Traffic", CC-BY
BLOCKED = "https://www.youtube.com/watch?v=MNn9qKG2UFI"  # returned HTTP 403 to yt-dlp today


def idle(pg, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        busy = lambda: pg.locator('[data-testid="stStatusWidget"]').count() + pg.locator('[data-testid="stSkeleton"]').count()
        if busy() == 0:
            time.sleep(2.0)
            if busy() == 0:
                return
        time.sleep(0.5)


def report(pg, name):
    exc = pg.locator('[data-testid="stException"]').all_inner_texts()
    err = pg.locator('[data-testid="stAlertContentError"]').all_inner_texts()
    print(f"{name:<28} exceptions={len(exc)} errors={len(err)}")
    for e in exc[:1] + err[:2]:
        print("     ", e[:300].replace("\n", " | "))


def fetch(pg, url):
    box = pg.locator('[data-testid="stSelectbox"]').filter(has_text="Ingest Mode").first
    box.click(); time.sleep(0.8); pg.get_by_role("option", name="YouTube Video URL").click(); idle(pg)
    inp = pg.locator('[data-testid="stTextInput"]').filter(has_text="YouTube Stream URL").locator("input")
    inp.fill(url); inp.press("Enter"); idle(pg)
    for attempt in range(3):
        pg.get_by_role("button", name="Fetch YouTube Clip").click()
        time.sleep(3); idle(pg, timeout=600)
        if pg.get_by_text("Stream Loaded").count() or pg.get_by_text("Download failed").count():
            break
        print("fetch click not registered, retrying")


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page(viewport={"width": 1440, "height": 1100})
    pg.goto("http://localhost:8597/video-analysis"); pg.wait_for_selector("text=Ingest Mode", timeout=180000); idle(pg)
    t0 = time.time(); fetch(pg, GOOD); print("fetch took", round(time.time() - t0), "s")
    pg.get_by_text("Ingest Mode").first.scroll_into_view_if_needed(); time.sleep(1)
    pg.screenshot(path=str(IMG / "40_youtube_fetched.png")); report(pg, "40_youtube_fetched")
    pg.get_by_role("button", name="Execute Video Analysis & Generate Plan").click()
    t1 = time.time()
    try:
        pg.wait_for_selector("text=Inference & Actuation Complete", timeout=600000); idle(pg)
    except Exception:
        pg.screenshot(path=str(IMG.parent / "yt_timeout_debug.png")); report(pg, "TIMEOUT"); raise
    print("analysis took", round(time.time() - t1), "s")
    pg.get_by_text("Annotated Video with Live HUD").first.scroll_into_view_if_needed(); time.sleep(1.5)
    pg.screenshot(path=str(IMG / "41_youtube_results.png")); report(pg, "41_youtube_results")
    pg.close()

    pg = b.new_page(viewport={"width": 1440, "height": 1100})
    pg.goto("http://localhost:8597/video-analysis"); pg.wait_for_selector("text=Ingest Mode", timeout=180000); idle(pg)
    fetch(pg, BLOCKED)
    pg.get_by_text("Ingest Mode").first.scroll_into_view_if_needed(); time.sleep(1)
    pg.screenshot(path=str(IMG / "42_youtube_blocked.png")); report(pg, "42_youtube_blocked")
    b.close()
