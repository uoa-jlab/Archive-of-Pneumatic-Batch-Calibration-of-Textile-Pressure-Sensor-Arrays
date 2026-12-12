#!/usr/bin/env python3
"""Per-plateau conductance from a run_sweep.py run.

  analyze_sweep.py <session> <label> [--last 10]

For each "<label> hold <dir> <g>" .. "<label> end <dir> <g>" window: median mV of
the last N s per pad, chamber gauge mean/ripple. mV -> G (uS) with the Rfb=8.2k
quadratic fits (rows 0-2 ADC1, rows 3-4 ADC2), V0 = each pad's own zero taken
right before the sweep. GPIO45 (c6) leak removed per frame-median:
G_true(r,c<6) = G_meas - G(r,6)*G11/(G11 + sum_r G(r,6)). Clipped pads -> NaN.
Writes analysis/<label>_plateaus.csv and prints field / hysteresis summaries.
"""
import argparse, csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import rec

ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("label")
ap.add_argument("--last", type=float, default=10); A = ap.parse_args()
D = Path(A.session); Z = 3.426; R11 = 10.0e3
f1 = json.load(open(D / "analysis/r01b_adc1_fit.json")); f2 = json.load(open(D / "analysis/r01b_adc2_fit.json"))
C1 = np.array([f1["c1"]] * 21 + [f2["c1"]] * 14); C2 = np.array([f1["c2"]] * 21 + [f2["c2"]] * 14)
CLIP = np.array([3150.0] * 21 + [3100.0] * 14)

ev = [(float(r[0]), r[1]) for r in list(csv.reader(open(D / "events.csv")))[1:]]
ev = [(t, l[len(A.label) + 1:]) for t, l in ev if l.startswith(A.label + " ")]
pr = np.array([[float(r[0]), float(r[1])] for r in list(csv.reader(open(D / "pressure.csv")))[1:] if r[0]])
tz = [t for t, l in ev if l == "zero before sweep"][-1]
Z = float(np.median(pr[(pr[:, 0] >= tz - 10) & (pr[:, 0] <= tz), 1]))   # MPX zero from this run (3.426 before the 2026-09-25 Vs fix, 0.384 after)
V0 = np.median(rec.load_stream(D, tz - 10, tz)[:, 1:], 0)


def mv_to_G(v):
    """invert V - V0 = c1 G + c2 G^2 (c2 < 0) for the smaller root, uS."""
    dv = v - V0
    disc = np.clip(C1 ** 2 + 4 * C2 * dv, 0, None)
    return (-C1 + np.sqrt(disc)) / (2 * C2)


holds = [(t, l) for t, l in ev if l.startswith("hold ")]
ends = {l.replace("end ", ""): t for t, l in ev if l.startswith("end ")}
out = []
for t0, l in holds:
    key = l.replace("hold ", ""); t1 = ends.get(key)
    if t1 is None:
        continue
    d, g = key.split(); g = float(g)
    a = rec.load_stream(D, t1 - A.last, t1)
    v = np.median(a[:, 1:], 0)
    clipped = v >= CLIP
    G = mv_to_G(v).reshape(5, 7)
    # D13 is shared by the 5 c6 pads: node V = Vref*Gsum/(Gsum+G11), so row r leaks
    # G_r*G11/(G11+Gsum) during every other column's slot (-> 1/(R_r+R11) for one row).
    g6 = np.clip(G[:, 6], 0, None); G11 = 1e6 / R11
    leak = g6 * G11 / (G11 + g6.sum())
    G[:, :6] -= leak[:, None]
    G = G.ravel(); G[clipped] = np.nan
    G[np.repeat(clipped.reshape(5, 7)[:, 6], 7)] = np.nan   # c6 clipped -> leak unknown for whole row
    p = pr[(pr[:, 0] >= t1 - A.last) & (pr[:, 0] <= t1), 1] - Z
    out.append((d, g, p.mean(), p.max() - p.min(), G, int(clipped.sum())))

with open(D / f"analysis/{A.label}_plateaus.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["dir", "target_gauge", "gauge_mean", "ripple", "n_clipped", *[f"G{i}" for i in range(35)]])
    for d, g, pm, rip, G, nc in out:
        w.writerow([d, g, f"{pm:.3f}", f"{rip:.3f}", nc, *[("" if np.isnan(x) else f"{x:.3f}") for x in G]])

np.set_printoptions(linewidth=160, suppress=True)
print(" dir   target  gauge  ripple  clipped  medianG_uS")
for d, g, pm, rip, G, nc in out:
    print(f" {d:4s} {g:6.1f}  {pm:6.2f}  {rip:5.2f}   {nc:3d}    {np.nanmedian(G):8.1f}")
ups = {g: G for d, g, pm, rip, G, nc in out if d == "up"}
for g in (10.0, 20.0):
    if g in ups:
        G = ups[g]; print(f"\nG map at {g} kPa up (uS):"); print(np.round(G, 1).reshape(5, 7))
        print(f"relative to median:"); print(np.round(G / np.nanmedian(G), 2).reshape(5, 7))
dn = {g: G for d, g, pm, rip, G, nc in out if d == "down"}
common = [g for g in ups if g in dn]
if common:
    print("\nhysteresis (down-up)/G_max_up, median over pads, per level:")
    gmax = np.nanmax(np.array([ups[g] for g in ups]), 0)
    for g in sorted(common):
        h = (dn[g] - ups[g]) / gmax
        print(f"  {g:5.1f} kPa  {np.nanmedian(h)*100:6.1f} %FS   (pads {np.isfinite(h).sum()})")
