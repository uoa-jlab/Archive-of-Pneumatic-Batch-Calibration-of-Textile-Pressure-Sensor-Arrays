#!/usr/bin/env python3
"""Log IMADA force at 2 Hz to analysis/imada_log_<label>.csv until killed."""
import csv, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import pcal
S = Path(sys.argv[1]); f = open(S / "analysis" / f"imada_log_{sys.argv[2]}.csv", "a", newline=""); w = csv.writer(f)
if f.tell() == 0: w.writerow(["t", "imada_N", "raw"])
while True:
    t = time.time()
    try:
        im = pcal._req("GET", "/api/v1/readings/imada"); w.writerow([f"{t:.3f}", im.get("value"), im.get("raw_line")]); f.flush()
    except Exception as e:
        print("err", e, flush=True)
    time.sleep(max(0, 0.5 - (time.time() - t)))
