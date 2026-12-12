#!/usr/bin/env python3
"""Creep + recovery (plan 10 step 2). Compressor must already be ON.

  run_creep.py <session> <label> [--kpa 20] [--hold 300] [--recover 300]

Marks "<label> creep start" (pressure reached), "<label> creep end",
"<label> recovery start" (back at zero), "<label> recovery end".
Plugin-style: set_target only; the final state holds the baseline.
"""
import argparse, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pcal, rec

ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("label")
ap.add_argument("--kpa", type=float, default=20); ap.add_argument("--hold", type=float, default=300)
ap.add_argument("--recover", type=float, default=300); A = ap.parse_args()
S = Path(A.session); Z = pcal.ZERO_READING_KPA


def mark(s):
    rec.mark(S, f"{A.label} {s}")


def hold(target, secs):
    t0 = time.time()
    while time.time() - t0 < secs:
        u = pcal.uno(); pcal.safety_check(u, target); time.sleep(pcal.POLL_S)


try:
    target = A.kpa + Z
    pcal.set_target(target); pcal.wait_stable(target, 90)
    mark(f"creep start {A.kpa}"); hold(target, A.hold); mark("creep end")
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA)
    t0 = time.time()
    while pcal.gauge(pcal.uno()) > 0.3 and time.time() - t0 < 120:
        time.sleep(pcal.POLL_S)
    mark("recovery start"); hold(pcal.PRESSURE_BASELINE_KPA, A.recover); mark("recovery end")
    pcal.log("DONE: holding baseline. Next: operator turns compressor OFF, then pcal residual_test.")
except pcal.Runaway as e:
    mark(f"ABORT runaway: {e}"); pcal.log(f"ABORT {e} -> operator: compressor OFF + vent"); sys.exit(2)
except KeyboardInterrupt:
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA); mark("ABORT by operator -> baseline"); raise
