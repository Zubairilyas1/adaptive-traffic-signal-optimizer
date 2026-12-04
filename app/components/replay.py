"""Side-by-side playback of recorded SUMO episodes (one panel per controller).

The traces come from src/sumo/replay.py (scripts/record_replays.py): real
vehicle positions from TraCI, one frame per simulated second, same demand and
seed for every controller. All panels share one clock, so the controllers can
be compared second by second.
"""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src import config

REPLAY_PATH = config.ROOT / "reports" / "replays" / "stress_seed42.json"

_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:__BG__;color:__FG__}
.row{display:flex;flex-wrap:wrap;gap:10px;justify-content:center}
.panel{flex:1 1 260px;max-width:340px;border:1px solid __BORDER__;border-radius:10px;padding:8px;background:__CARD__}
.title{font-weight:700;font-size:14px;margin-bottom:4px}
.stats{font-size:12px;color:__MUTED__;line-height:1.5;font-variant-numeric:tabular-nums}
canvas{width:100%;height:auto;display:block;border-radius:6px;background:__GROUND__}
.ctl{display:flex;gap:10px;align-items:center;margin:8px 4px;font-size:13px;flex-wrap:wrap}
button{border:1px solid __BORDER__;background:__CARD__;color:__FG__;border-radius:6px;padding:4px 12px;cursor:pointer;font-weight:600}
input[type=range]{flex:1;min-width:140px}
</style></head><body>
<div class="ctl"><button id="play">Play</button>
<input id="seek" type="range" min="0" value="0">
<span id="clock" style="font-variant-numeric:tabular-nums">t = 0 s</span>
<select id="speed"><option value="1">1x</option><option value="5" selected>5x</option><option value="10">10x</option><option value="20">20x</option></select></div>
<div class="row" id="row"></div>
<script>
const DATA = __DATA__;
const traces = DATA.traces;
const n = Math.min(...traces.map(t => t.frames.length));
const seek = document.getElementById('seek'); seek.max = n - 1;
const VIEW = 200, C = 200, PX = 300;  // metres from the centre shown, junction centre, canvas size
const cols = {g:'#16a34a', y:'#eab308', r:'#dc2626'};
function heads(sig){  // [NS colour, EW colour]
  if(sig==='ns_green') return ['g','r']; if(sig==='ns_yellow') return ['y','r'];
  if(sig==='ew_green') return ['r','g']; if(sig==='ew_yellow') return ['r','y']; return ['r','r'];
}
const panels = traces.map(tr => {
  const d = document.createElement('div'); d.className = 'panel';
  d.innerHTML = `<div class="title">${tr.controller}</div><canvas width="${PX}" height="${PX}"></canvas>
    <div class="stats"></div>`;
  document.getElementById('row').appendChild(d);
  const cum = []; let s = 0; tr.frames.forEach(f => { s += f.queue + f.pending; cum.push(s); });
  return {tr, cv: d.querySelector('canvas'), st: d.querySelector('.stats'), cum};
});
const k = PX / (2 * VIEW);
const sx = x => (x - (C - VIEW)) * k, sy = y => PX - (y - (C - VIEW)) * k;
function draw(i){
  panels.forEach(p => {
    const f = p.tr.frames[i], g = p.cv.getContext('2d');
    g.clearRect(0, 0, PX, PX);
    g.fillStyle = '__ROAD__';
    const w = 13 * k;  // two lanes each way
    g.fillRect(0, PX/2 - w, PX, 2*w); g.fillRect(PX/2 - w, 0, 2*w, PX);
    g.strokeStyle = '__LANE__'; g.setLineDash([4,4]); g.beginPath();
    g.moveTo(0, PX/2); g.lineTo(PX/2 - w, PX/2); g.moveTo(PX/2 + w, PX/2); g.lineTo(PX, PX/2);
    g.moveTo(PX/2, 0); g.lineTo(PX/2, PX/2 - w); g.moveTo(PX/2, PX/2 + w); g.lineTo(PX/2, PX); g.stroke();
    g.setLineDash([]);
    const [ns, ew] = heads(f.signal);
    const bar = (x, y, ww, hh, c) => { g.fillStyle = cols[c]; g.fillRect(x, y, ww, hh); };
    bar(PX/2 - w, PX/2 - w - 4, w, 4, ns);       // northbound stop line (traffic from N)
    bar(PX/2, PX/2 + w, w, 4, ns);               // traffic from S
    bar(PX/2 + w, PX/2 - w, 4, w, ew);           // traffic from E
    bar(PX/2 - w - 4, PX/2, 4, w, ew);           // traffic from W
    for (const c of f.cars){
      g.fillStyle = c[3] ? '#ef4444' : '#2563eb';
      g.save(); g.translate(sx(c[0]), sy(c[1])); g.rotate(c[2] * Math.PI / 180);
      g.fillRect(-1.6, -3, 3.2, 6); g.restore();
    }
    p.st.innerHTML = `waiting at the junction: <b>${f.queue}</b> &middot; not yet entered: <b>${f.pending}</b><br>
      delay so far: <b>${(p.cum[i] / 3600).toFixed(1)}</b> vehicle-hours &middot; switches: ${p.tr.switches}<br>
      whole run: mean delay <b>${p.tr.mean_delay_s.toFixed(1)} s</b>/vehicle`;
  });
  document.getElementById('clock').textContent = `t = ${traces[0].frames[i].t.toFixed(0)} s`;
}
let i = 0, timer = null;
seek.oninput = () => { i = +seek.value; draw(i); };
document.getElementById('play').onclick = e => {
  if (timer){ clearInterval(timer); timer = null; e.target.textContent = 'Play'; return; }
  e.target.textContent = 'Pause';
  timer = setInterval(() => {
    i = Math.min(n - 1, i + 1); seek.value = i; draw(i);
    if (i >= n - 1){ clearInterval(timer); timer = null; e.target.textContent = 'Play'; }
  }, 1000 / +document.getElementById('speed').value);
};
document.getElementById('speed').onchange = () => { if (timer){ document.getElementById('play').click(); document.getElementById('play').click(); } };
draw(0);
</script></body></html>"""


def replay_html(data: dict, dark: bool = False) -> str:
    pal = ({"BG": "#0b0f14", "FG": "#e5e7eb", "CARD": "#111827", "BORDER": "#374151", "MUTED": "#9ca3af",
            "GROUND": "#1f2937", "ROAD": "#4b5563", "LANE": "#e5e7eb"} if dark else
           {"BG": "#ffffff", "FG": "#0f172a", "CARD": "#ffffff", "BORDER": "#e2e8f0", "MUTED": "#64748b",
            "GROUND": "#ecfdf5", "ROAD": "#cbd5e1", "LANE": "#ffffff"})
    html = _HTML
    for key, val in pal.items():
        html = html.replace(f"__{key}__", val)
    # JSON is embedded in a <script>: escape "</" so data can never close the tag
    return html.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))


def render_replay(path: Path = REPLAY_PATH, dark: bool = False) -> None:
    if not path.exists():
        st.info("No recorded replay yet. Run `python scripts/record_replays.py` to record one.")
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    tr = data["traces"]
    st.caption(
        f"Recorded SUMO runs: same demand ({', '.join(f'{k} {v:.0f}' for k, v in tr[0]['demand'].items())} veh/h) "
        f"and seed ({tr[0]['seed']}) for every controller, {tr[0]['duration_s']:.0f} s each. "
        "Blue = moving, red = halted. Signal bars at the stop lines show the real signal state. "
        "Delay so far = vehicle-seconds of waiting at the junction plus waiting to enter the network."
    )
    st.iframe(replay_html(data, dark), height=560)
