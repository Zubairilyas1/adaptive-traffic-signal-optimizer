# Manual test tools

Browser-driven tests used to produce `docs/manual` (Playwright + the installed Microsoft Edge).
Start the app on port 8597 first:

    .venv\Scripts\python.exe -m streamlit run app\streamlit_app.py --server.port 8597

| Script | What it does |
|---|---|
| `manual_walk.py` | Full walkthrough with the road video: ROI upload, video upload, 4-point calibration, analysis, every result tab and every other studio; writes `docs/manual/img/*.png` |
| `yt_walk.py` | The app's YouTube URL ingest mode (a CC BY clip, then a URL YouTube refuses) |
| `cctv_check.py` | Live CCTV studio with the video file as the stream source |
| `pw_sweep.py` | Every page in light and dark mode: exceptions, error boxes, console errors |
| `speed_check.py` | Ground speeds inside the calibrated rectangle (no browser) |

Videos (CC BY): Karol Majek, "4K Road traffic video for object detection and tracking" (youtu.be/MNn9qKG2UFI);
"Monitoring CCTV Street Traffic" (youtu.be/9iz9N4aKgrU).
