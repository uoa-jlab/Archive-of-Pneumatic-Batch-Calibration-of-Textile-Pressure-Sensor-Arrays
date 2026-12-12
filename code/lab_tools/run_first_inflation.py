#!/usr/bin/env python3
"""S1+S2: first inflation of the day. Compressor must already be ON (confirmed by the operator).

A  sanity      gauge 5 kPa, hold 15 s
B  leak        gauge 10 kPa, hold 10 s, retarget baseline (intake stays closed), watch 60 s
C  preload     10 x (gauge 40 kPa hold 12 s -> target baseline, wait for leak-down)
               = break-in + preload-effect data (plan 10 step 3) + leak curve from 40
D  hold at the 3.5 kPa baseline (PressureControlPlugin.handleStop step 1) and exit;
   compressor OFF + residual test are done afterwards, after the operator confirms.

Gauge = MPX reading - 3.426 (zero verified with the tube open to atmosphere).
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pcal, rec

SESSION = Path(sys.argv[1])
Z = pcal.ZERO_READING_KPA
N_CYCLES = int(sys.argv[2]) if len(sys.argv) > 2 else 10


def mark(s):
    rec.mark(SESSION, s)


def hold(target, secs):
    t0 = time.time(); u = None
    while time.time() - t0 < secs:
        u = pcal.uno(); pcal.safety_check(u, target); time.sleep(pcal.POLL_S)
    return u


def go(gauge_kpa, timeout=120):
    target = gauge_kpa + Z
    pcal.set_target(target)
    t0 = time.time()
    ok, u = pcal.wait_stable(target, timeout)
    pcal.log(f"  target gauge {gauge_kpa} -> stable={ok} in {time.time()-t0:.1f}s at {u and round(pcal.gauge(u),2)}")
    return ok, target


def leak_down(below_gauge=0.5, timeout=240):
    """Baseline target: intake stays closed, pressure falls only by natural leak.

    Guard that does not trust the valve flag: if pressure climbs 1.5 kPa above
    where the leak-down started, air is getting in -> stop and abort.
    """
    start = pcal.gauge(pcal.uno())
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA)
    t0 = time.time()
    while time.time() - t0 < timeout:
        u = pcal.uno(); pcal.safety_check(u, pcal.PRESSURE_BASELINE_KPA)
        if pcal.gauge(u) > start + 1.5:
            pcal.stop(); raise pcal.Runaway(f"rising during leak-down: {start:.2f} -> {pcal.gauge(u):.2f}")
        if pcal.gauge(u) < below_gauge:
            break
        time.sleep(pcal.POLL_S)
    dt = time.time() - t0
    pcal.log(f"  leak-down to {pcal.gauge(u):.2f} gauge in {dt:.1f}s")
    return dt


try:
    mark("S2 first inflation start (h=11.7mm, blocks 20+5)")
    mark("A sanity gauge5"); go(5); hold(5 + Z, 15)
    mark("B leak test gauge10"); go(10); hold(10 + Z, 10)
    # Plugin-style: retarget to baseline (never stop with the compressor on).
    mark("B retarget baseline, watching natural leak 60 s")
    first = pcal.gauge(pcal.uno())
    leak_down(below_gauge=-99, timeout=60)
    last = pcal.gauge(pcal.uno())
    pcal.log(f"  leak: {first:.2f} -> {last:.2f} gauge kPa in 60 s ({(first-last):.2f} kPa/min)")
    mark(f"B leak result {first:.2f}->{last:.2f} kPa/60s")
    for k in range(1, N_CYCLES + 1):
        mark(f"C cycle {k} up gauge40")
        go(40, timeout=150); hold(40 + Z, 12)
        mark(f"C cycle {k} down")
        leak_down()
    mark("D hold baseline 3.5; waiting for the operator to turn compressor OFF")
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA)
    pcal.log("DONE: holding baseline. Next: operator turns compressor OFF, then pcal residual_test.")
except pcal.Runaway as e:
    mark(f"ABORT runaway: {e}"); pcal.log(f"ABORT {e} -> operator: compressor OFF + vent"); sys.exit(2)
except KeyboardInterrupt:
    pcal.set_target(pcal.PRESSURE_BASELINE_KPA); mark("ABORT by operator -> baseline"); raise
