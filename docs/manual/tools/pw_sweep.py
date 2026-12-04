"""Sweep every page in light and dark mode: Streamlit exceptions, console errors, screenshots."""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent / "out" / "sweep"
OUT.mkdir(parents=True, exist_ok=True)
PAGES = ["", "video-analysis", "model-evaluation", "live-cctv", "signal-plan", "rl-digital-twin",
         "nema-controller", "green-wave"]
only = sys.argv[1:] or None


def idle(pg, timeout=180):
    t0 = time.time()
    pg.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=timeout * 1000)
    while time.time() - t0 < timeout:
        busy = lambda: pg.locator('[data-testid="stStatusWidget"]').count() + pg.locator('[data-testid="stSkeleton"]').count()
        if busy() == 0:
            time.sleep(2.0)
            if busy() == 0:
                return
        time.sleep(0.5)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    for mode in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 1440, "height": 4200})
        pg = ctx.new_page()
        errors = []
        pg.on("console", lambda m: errors.append(m.text[:200]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("PAGEERROR " + str(e)[:200]))
        pg.goto("http://localhost:8597/"); idle(pg)
        if mode == "dark":
            pg.get_by_text("Dark Theme").first.click(); idle(pg)
        for path in PAGES:
            if only and (path or "hub") not in only:
                continue
            errors.clear()
            # navigate inside the same session (keeps the theme) via the sidebar link
            if path:
                pg.locator(f'[data-testid="stSidebarNav"] a[href$="/{path}"]').first.click()
            else:
                pg.locator('[data-testid="stSidebarNav"] a').first.click()
            idle(pg); time.sleep(1.5)
            exc = pg.locator('[data-testid="stException"]').all_inner_texts()
            warn = pg.locator('[data-testid="stAlertContentError"]').all_inner_texts()
            name = f"{mode}_{path or 'hub'}"
            pg.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
            print(f"{name:<28} exceptions={len(exc)} st.error={len(warn)} console_errors={len(errors)}")
            for e in exc[:2]:
                print("   EXC:", e[:300].replace("\n", " | "))
            for e in warn[:2]:
                print("   ERR:", e[:200].replace("\n", " | "))
            for e in errors[:4]:
                print("   CONSOLE:", e)
        ctx.close()
    b.close()
