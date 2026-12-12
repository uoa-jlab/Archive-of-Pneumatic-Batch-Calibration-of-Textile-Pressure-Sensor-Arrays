#!/usr/bin/env python3
"""Log raw UNO/MPX readings (kPa, ADC, V) at 2 Hz to analysis/mpx_log_<label>.csv until killed."""
import csv, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import pcal
S = Path(sys.argv[1]); f = open(S / "analysis" / f"mpx_log_{sys.argv[2]}.csv", "a", newline=""); w = csv.writer(f)
if f.tell() == 0: w.writerow(["t", "kpa", "adc", "voltage", "control", "valve"])
while True:
    t = time.time()
    try:
        u = pcal.uno(); w.writerow([f"{t:.3f}", u["pressure_kpa"], u["adc"], u["voltage"], int(u["control_enabled"]), int(u["valve_open"])]); f.flush()
    except Exception as e:
        print("err", e, flush=True)
    time.sleep(max(0, 0.5 - (time.time() - t)))
