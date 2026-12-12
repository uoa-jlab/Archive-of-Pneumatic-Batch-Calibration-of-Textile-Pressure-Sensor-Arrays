#!/usr/bin/env python3
"""IMADA flush-plate field map: one probe position per call. Compressor must be ON.

  run_imada.py <session> <pos_label> [--preload 2] [--seq 5,10,20,30,40] [--reps 3] [--dwell 15]

Logs EVERY poll (chamber gauge, target, valve, IMADA force) to
analysis/imada_<pos_label>.csv itself, independent of rec.py (which restarts
while the AC14 is off). Also marks events. Sequence: 10 s unloaded zero at
baseline -> preload x N (40 kPa) -> reps x ascending seq, each level held
`dwell` s -> back to baseline, 10 s zero. Plugin-style: set_target only.
"""
import argparse, csv, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pcal, rec

ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("pos")
ap.add_argument("--preload", type=int, default=2); ap.add_argument("--preload-kpa", type=float, default=25); ap.add_argument("--seq", default="5,10,15,20,25")
ap.add_argument("--reps", type=int, default=3); ap.add_argument("--dwell", type=float, default=15)
A = ap.parse_args()
S = Path(A.session); Z = pcal.ZERO_READING_KPA; label = f"IM_{A.pos}"
out = open(S / "analysis" / f"imada_{A.pos}.csv", "a", newline="")
W = csv.writer(out)
if out.tell() == 0:
    W.writerow(["t", "phase", "target_gauge", "gauge", "valve", "imada_N", "imada_raw"])
phase = ["init", float("nan")]


def poll(target):
    r = pcal._req("GET", "/api/v1/readings/all"); u = r["uno"]; im = r.get("imada") or {}
    pcal.safety_check(u, target)
    W.writerow([f"{time.time():.3f}", phase[0], phase[1], f"{pcal.gauge(u):.3f}", int(u["valve_open"]),
                im.get("value", ""), im.get("raw_line", "")]); out.flush()
    return u


def hold(target, secs):
    t0 = time.time()
    while time.time() - t0 < secs:
        poll(target); time.sleep(pcal.POLL_S)


def settle(target, timeout=90):
    n = 0; t0 = time.time()
    while time.time() - t0 < timeout:
        u = poll(target)
        n = n + 1 if abs(u["pressure_kpa"] - target) <= pcal.STABLE_TOLERANCE_KPA else 0
        if n >= pcal.STABLE_CONFIRM_SAMPLES:
            return True
        time.sleep(pcal.POLL_S)
    pcal.log(f"  WARN not strictly stable at {target - Z:.1f}"); return False


def to_zero(timeout=120):
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA); t0 = time.time()
    while time.time() - t0 < timeout:
        if pcal.gauge(poll(pcal.PRESSURE_BASELINE_KPA)) < 0.3:
            return
        time.sleep(pcal.POLL_S)


try:
    rec.mark(S, f"{label} start")
    phase[:] = ["zero_before", 0.0]; hold(pcal.PRESSURE_BASELINE_KPA, 10)
    for k in range(A.preload):
        phase[:] = ["preload", A.preload_kpa]; pcal.set_target(A.preload_kpa + Z); settle(A.preload_kpa + Z); hold(A.preload_kpa + Z, 3); to_zero()
    seq = [float(x) for x in A.seq.split(",")]
    for rep in range(1, A.reps + 1):
        for g in seq:
            phase[:] = [f"settle_r{rep}", g]; pcal.set_target(g + Z); settle(g + Z)
            phase[:] = [f"hold_r{rep}", g]; rec.mark(S, f"{label} hold r{rep} {g}"); hold(g + Z, A.dwell)
        phase[:] = ["vent", 0.0]; to_zero()
    phase[:] = ["zero_after", 0.0]; hold(pcal.PRESSURE_BASELINE_KPA, 10)
    rec.mark(S, f"{label} done"); pcal.set_target(pcal.PRESSURE_BASELINE_KPA)
    pcal.log("DONE: holding baseline. Next: operator turns compressor OFF, then pcal residual_test.")
except pcal.Runaway as e:
    rec.mark(S, f"{label} ABORT {e}"); pcal.log(f"ABORT {e} -> operator: compressor OFF + vent"); sys.exit(2)
