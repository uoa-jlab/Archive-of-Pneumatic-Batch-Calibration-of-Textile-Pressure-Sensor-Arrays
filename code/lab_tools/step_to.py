#!/usr/bin/env python3
"""One acceptance step: go to <gauge kPa>, settle, hold, print summary, KEEP holding there.

  step_to.py <session> <label> <gauge_kPa> [--hold 20]

Logs every poll (gauge, valve, IMADA) to analysis/step_<label>.csv. Leaves the
controller at that target so the operator can inspect the chamber before the next
step (plugin-style: set_target only; never stop with the compressor on).
"""
import argparse, csv, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pcal, rec

ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("label"); ap.add_argument("kpa", type=float)
ap.add_argument("--hold", type=float, default=20); A = ap.parse_args()
S = Path(A.session); Z = pcal.ZERO_READING_KPA; target = A.kpa + Z
f = open(S / "analysis" / f"step_{A.label}.csv", "a", newline=""); w = csv.writer(f)
if f.tell() == 0:
    w.writerow(["t", "target_gauge", "gauge", "valve", "imada_N"])


def poll():
    r = pcal._req("GET", "/api/v1/readings/all"); u = r["uno"]; im = r.get("imada") or {}
    pcal.safety_check(u, target)
    w.writerow([f"{time.time():.3f}", A.kpa, f"{pcal.gauge(u):.3f}", int(u["valve_open"]), im.get("value", "")]); f.flush()
    return u, im


try:
    rec.mark(S, f"{A.label} step {A.kpa}")
    pcal.set_target(target)
    n = 0; t0 = time.time()
    while time.time() - t0 < 90:
        u, _ = poll(); n = n + 1 if abs(u["pressure_kpa"] - target) <= pcal.STABLE_TOLERANCE_KPA else 0
        if n >= pcal.STABLE_CONFIRM_SAMPLES: break
        time.sleep(pcal.POLL_S)
    g, F = [], []; t0 = time.time()
    while time.time() - t0 < A.hold:
        u, im = poll(); g.append(pcal.gauge(u))
        if im.get("value") is not None: F.append(float(im["value"]))
        time.sleep(pcal.POLL_S)
    g = sorted(g); F = sorted(F)
    print(f"step {A.kpa}: gauge median {g[len(g)//2]:.2f} (min {g[0]:.2f} max {g[-1]:.2f}) kPa; "
          f"IMADA median {F[len(F)//2] if F else float('nan'):.3f} N -> p_contact {(F[len(F)//2]/176.0e-6/1000) if F else float('nan'):.2f} kPa")
    print("holding at this target; next step or baseline must be commanded explicitly")
except pcal.Runaway as e:
    rec.mark(S, f"{A.label} ABORT {e}"); print(f"ABORT {e} -> operator: compressor OFF + vent"); sys.exit(2)
