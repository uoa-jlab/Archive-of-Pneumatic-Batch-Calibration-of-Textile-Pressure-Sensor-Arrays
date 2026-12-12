#!/usr/bin/env python3
"""Preload + staircase sweep (up, optionally down). Compressor must already be ON.

  run_sweep.py <session> <label> [--preload N] [--seq 2,4,...,40] [--down] [--dwell 15]

Plugin-style only: every pressure change is a set_target (PSET); pressure goes
down by retargeting lower and letting the chamber leak. Never stop() here --
stopping happens after the operator turns the compressor OFF (pcal residual_test).
Marks each hold as "<label> hold <dir> <gauge>" / "<label> end <dir> <gauge>"
so analysis can cut the last N s of every plateau. Gauge = reading - 3.426.
"""
import argparse, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pcal, rec

ap = argparse.ArgumentParser()
ap.add_argument("session"); ap.add_argument("label")
ap.add_argument("--preload", type=int, default=0)
ap.add_argument("--preload-kpa", type=float, default=25)
ap.add_argument("--seq", default="2,4,6,8,10,12.5,15,17.5,20,22.5,25")
ap.add_argument("--down", action="store_true")
ap.add_argument("--dwell", type=float, default=15)
A = ap.parse_args()
S = Path(A.session); Z = pcal.ZERO_READING_KPA


def mark(s):
    rec.mark(S, f"{A.label} {s}")


def hold(target, secs):
    t0 = time.time()
    while time.time() - t0 < secs:
        u = pcal.uno(); pcal.safety_check(u, target); time.sleep(pcal.POLL_S)


def settle(target, timeout=90):
    ok, u = pcal.wait_stable(target, timeout)
    if not ok:
        pcal.log(f"  WARN not strictly stable at {target - Z:.2f} gauge (last {u and round(pcal.gauge(u), 2)}); continuing")
    return ok


def to_zero(timeout=120):
    start = pcal.gauge(pcal.uno())
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA)
    t0 = time.time()
    while time.time() - t0 < timeout:
        u = pcal.uno(); pcal.safety_check(u, pcal.PRESSURE_BASELINE_KPA)
        if pcal.gauge(u) > start + 1.5:
            pcal.stop(); raise pcal.Runaway(f"rising while venting: {start:.2f} -> {pcal.gauge(u):.2f}")
        if pcal.gauge(u) < 0.3:
            return
        time.sleep(pcal.POLL_S)


def step(g, direction):
    target = g + Z
    pcal.set_target(target)          # going down: intake stays shut, chamber leaks to target
    settle(target)
    mark(f"hold {direction} {g}")
    hold(target, A.dwell)
    mark(f"end {direction} {g}")


try:
    seq = [float(x) for x in A.seq.split(",")]
    mark(f"start preload={A.preload} seq={A.seq} down={A.down} dwell={A.dwell}")
    for k in range(1, A.preload + 1):
        pcal.set_target(A.preload_kpa + Z); settle(A.preload_kpa + Z); hold(A.preload_kpa + Z, 5)
        to_zero(); mark(f"preload {k} done")
    hold(pcal.PRESSURE_BASELINE_KPA, 20)
    mark("zero before sweep")
    for g in seq:
        step(g, "up")
    if A.down:
        for g in reversed(seq[:-1]):
            step(g, "down")
    to_zero(); hold(pcal.PRESSURE_BASELINE_KPA, 15); mark("zero after sweep")
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA)
    pcal.log("DONE: holding baseline. Next: operator turns compressor OFF, then pcal residual_test.")
except pcal.Runaway as e:
    mark(f"ABORT runaway: {e}"); pcal.log(f"ABORT {e} -> operator: compressor OFF + vent"); sys.exit(2)
except KeyboardInterrupt:
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA); mark("ABORT by operator -> baseline"); raise
