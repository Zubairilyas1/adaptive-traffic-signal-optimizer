"""Measure saturation headways per vehicle class in SUMO -> effective PCU factors.

Method (HCM-style discharge test): a queue of ONE vehicle class builds on the
N approach lane 0 behind a 120 s red, then the light turns green. An
instantInductionLoop at the stop line records when each vehicle crosses. The
saturation headway is the median headway from the 5th queued vehicle onward
(start-up lost time excluded, as in HCM). Effective PCU = h_class / h_car and
saturation flow = 3600 / h_car per lane.

These are properties of the SUMO vehicle models used in the PCU experiment, not
of real Pakistani traffic; they make the experiment internally consistent.

Usage
-----
    .\\.venv\\Scripts\\python.exe scripts\\calibrate_sumo_pcu.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402
from src.sumo.network import _sumo_bin, build_intersection  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from pcu_sumo_experiment import VTYPES, _ns_links  # noqa: E402

OUT = config.ROOT / "runs" / "pcu_calibration"
RED_S = 120
GREEN_S = 120
FIRST_COUNTED = 5  # HCM: headways stabilise after the 4th vehicle
SEEDS = (1, 2, 3)


def _measure(vclass: str, seed: int, ns: list[bool]) -> list[float]:
    routes = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<routes>\n'
        f'    <vType id="{vclass}" {VTYPES[vclass]}/>\n'
        f'    <flow id="q" type="{vclass}" begin="0" end="{RED_S}" period="1" '
        'from="N2C" to="C2S" departLane="0" departSpeed="max"/>\n</routes>\n'
    )
    red = "".join("r" for _ in ns)
    green = "".join("G" if x else "r" for x in ns)
    add = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<additional>\n'
        '    <tlLogic id="C" type="static" programID="cal" offset="0">\n'
        f'        <phase duration="{RED_S}" state="{red}"/>\n'
        f'        <phase duration="{GREEN_S}" state="{green}"/>\n'
        "    </tlLogic>\n"
        f'    <instantInductionLoop id="stop" lane="N2C_0" pos="-0.1" file="loop_{vclass}_{seed}.xml"/>\n'
        "</additional>\n"
    )
    (OUT / "cal.rou.xml").write_text(routes, encoding="utf-8")
    (OUT / "cal.add.xml").write_text(add, encoding="utf-8")
    subprocess.run(
        [_sumo_bin("sumo.exe"), "-c", str(OUT / "intersection.sumocfg"),
         "--route-files", str(OUT / "cal.rou.xml"), "--additional-files", str(OUT / "cal.add.xml"),
         "--step-length", "0.1", "--seed", str(seed), "--end", str(RED_S + GREEN_S),
         "--no-step-log", "true", "--no-warnings", "true"],
        check=True, capture_output=True,
    )
    loop = OUT / f"loop_{vclass}_{seed}.xml"
    times = sorted(float(e.get("time")) for e in ET.parse(str(loop)).getroot().iter("instantOut")
                   if e.get("state") == "leave" and float(e.get("time")) >= RED_S)
    loop.unlink()
    return times


def main() -> int:
    build_intersection(out_dir=OUT)
    ns = _ns_links(OUT / "intersection.net.xml")
    headway: dict[str, float] = {}
    queued: dict[str, int] = {}
    for vclass in VTYPES:
        hs = []
        for seed in SEEDS:
            t = _measure(vclass, seed, ns)
            queued[vclass] = len(t)
            hs += list(np.diff(t[FIRST_COUNTED - 1:]))
        headway[vclass] = float(np.median(hs))
    h_car = headway["car"]
    result = {
        "method": "single-class queue discharge after 120 s red; median headway from 5th vehicle; "
                  "instantInductionLoop at stop line; step 0.1 s",
        "saturation_headway_s": headway,
        "vehicles_discharged": queued,
        "effective_pcu": {c: h / h_car for c, h in headway.items()},
        "saturation_flow_veh_h_lane": 3600.0 / h_car,
        "literature_pcu": {c: config.PCU_FACTORS.get(c, 1.0) for c in VTYPES},
    }
    for c in VTYPES:
        print(f"{c:13s} headway {headway[c]:5.2f} s  effective PCU {result['effective_pcu'][c]:4.2f}  "
              f"(literature {result['literature_pcu'][c]})")
    print(f"saturation flow ~ {result['saturation_flow_veh_h_lane']:.0f} veh/h/lane (config assumes "
          f"{config.SATURATION_FLOW:.0f})")
    out = config.ROOT / "reports" / "sumo_pcu_calibration.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
