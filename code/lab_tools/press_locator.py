#!/usr/bin/env python3
"""Watch the live stream; on each new press, snapshot the camera and print the pad.

  press_locator.py <session> [threshold_mV]

A press = some pad rises > threshold above the zero taken at start. One event
per press (re-armed after all pads fall back under threshold/2).
"""
import subprocess, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import rec

D = Path(sys.argv[1]); THR = float(sys.argv[2]) if len(sys.argv) > 2 else 150
SNAP = Path(__file__).parent / "snap.sh"
(D / "photos").mkdir(exist_ok=True)


def tail(sec, nbytes=400_000):
    """last `sec` seconds of stream.csv, reading only the file tail."""
    with open(D / "stream.csv", "rb") as f:
        f.seek(0, 2); size = f.tell(); f.seek(max(0, size - nbytes))
        lines = f.read().decode(errors="ignore").splitlines()[1:]
    t_min = time.time() - sec; rows = []
    for ln in lines:
        x = ln.split(",")
        if len(x) >= 38 and x[0][:1].isdigit() and float(x[0]) >= t_min:
            rows.append([float(v) for v in x[3:38]])
    return np.array(rows)


zero = np.median(tail(3), 0)
print(time.strftime("%H:%M:%S"), "armed", flush=True)
armed, n = True, 0
while True:
    a = tail(0.4)
    if len(a) == 0:
        time.sleep(0.3); continue
    d = np.median(a, 0) - zero
    top = int(d.argmax())
    if armed and d[top] > THR:
        n += 1
        name = D / "photos" / f"press_{n:02d}_r{top//7}c{top%7}"
        subprocess.run([str(SNAP), str(name)], capture_output=True)
        second = int(np.argsort(d)[-2])
        print(f"{time.strftime('%H:%M:%S')} press {n}: r{top//7}c{top%7} (+{d[top]:.0f} mV; next r{second//7}c{second%7} +{d[second]:.0f}) photo {name.name}.jpg", flush=True)
        armed = False
    elif not armed and d.max() < THR / 2:
        armed = True
    time.sleep(0.25)
