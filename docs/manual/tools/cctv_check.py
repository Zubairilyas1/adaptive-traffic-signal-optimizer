import time
from pathlib import Path
from playwright.sync_api import sync_playwright
IMG = Path(r"D:/5th Semester/2.AI/Project/docs/manual/img")
VIDEO = r"D:\5th Semester\2.AI\Project\data\youtube\road_majek_60s.mp4"
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto("http://localhost:8597/live-cctv"); pg.wait_for_selector("text=Start Stream", timeout=180000); time.sleep(4)
    pg.get_by_text("Custom Network RTSP / IP Camera").first.click(); time.sleep(3)
    url = pg.locator('[data-testid="stTextInput"]').filter(has_text="RTSP Stream URL").locator("input")
    url.fill(VIDEO); url.press("Enter"); time.sleep(3)
    pg.get_by_role("button", name="Start Stream").click(); time.sleep(20)
    pg.screenshot(path=str(IMG / "23_live_cctv_streaming.png"))
    print(pg.locator('[data-testid="stMain"]').inner_text()[:700].replace("\n", " | "))
    pg.get_by_role("button", name="Stop Stream").click(); time.sleep(3)
    b.close()
