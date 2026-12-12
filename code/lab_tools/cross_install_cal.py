#!/usr/bin/env python3
"""Does a per-pad pneumatic calibration belong to the sensor or to one placement?

  cross_install_cal.py <session>

Per pad: p = poly2(sqrt(G)) fitted on the calibration sweeps (levels 3-20 kPa gauge).
Evaluated on 6-20 kPa plateaus of other sweeps; truth = measured chamber gauge.
Scenarios:
  A  within install #1   : calibrate L2B2,L2B3b,L2B4  -> predict L2B5, L2B6b (same placement)
  B  across installs     : calibrate L2B2,L2B3b,L2B4,L2B5 (install #1) -> predict L3I2,L3I3,L3I4,L3I6
  C  leave-one-install-out: calibrate on the other 4 installs' main sweeps -> predict the 5th
  0  baseline               : one pooled curve for all pads, install #1 -> #2,#3,#4,#6
  D  single-point re-zero : B, then rescale each pad by one reference level (10.5 kPa) of the
                            target install (a quick on-site "one-point" recalibration)
Pads: rows 0,2,3,4 (r1 excluded); a pad/level is used only where G is finite in the sweep.
Prints per level |error| median (kPa and %), RMSE, and bias; writes analysis/cross_install_cal.csv.
"""
import csv, sys
from pathlib import Path
import numpy as np

D = Path(sys.argv[1])
KEEP = [i for i in range(35) if not 7 <= i < 14]
INST1 = ["L2B2", "L2B3b", "L2B4", "L2B5"]
MAIN = {"#1": "L2B5", "#2": "L3I2", "#3": "L3I3", "#4": "L3I4", "#6": "L3I6"}
# plateau x pad cells hit by a verified FPC contact fault (scan_contacts.py): L3I6 7 kPa, c6 open
BAD = {("L3I6", 7.0): [r * 7 + 6 for r in range(5)]}
EVAL = [6.0, 7.0, 8.0, 9.0, 10.5, 12.0, 13.5, 15.0, 16.5, 18.0, 19.0, 20.0]


def load(label):
    out = []
    for r in csv.DictReader(open(D / f"analysis/{label}_plateaus.csv")):
        if r["dir"] != "up":
            continue
        G = np.array([float(r[f"G{i}"]) if r[f"G{i}"] else np.nan for i in range(35)])
        for i in BAD.get((label, float(r["target_gauge"])), []):
            G[i] = np.nan
        out.append((float(r["target_gauge"]), float(r["gauge_mean"]), G))
    return out


cache = {}


def S(l):
    if l not in cache:
        cache[l] = load(l)
    return cache[l]


def fit(labels):
    co = {}
    for i in KEEP:
        x, y = [], []
        for l in labels:
            for tg, pg, G in S(l):
                if 3.0 <= tg <= 20.0 and np.isfinite(G[i]) and G[i] > 0:
                    x.append(np.sqrt(G[i])); y.append(pg)
        if len(x) >= 6:
            co[i] = np.polyfit(x, y, 2)
    return co


def predict(co, labels, scale=None):
    rows = []
    for l in labels:
        for tg, pg, G in S(l):
            if tg not in EVAL:
                continue
            for i, c in co.items():
                if np.isfinite(G[i]) and G[i] > 0:
                    g = G[i] * (scale[l][i] if scale else 1.0)
                    rows.append((l, tg, pg, i, float(np.polyval(c, np.sqrt(g)))))
    return rows


def one_point_scale(co, labels, ref=10.5):
    """per pad G multiplier so the calibration reproduces the chamber pressure at `ref`."""
    sc = {}
    for l in labels:
        sc[l] = {}
        lvl = [(pg, G) for tg, pg, G in S(l) if tg == ref][0]
        for i, c in co.items():
            Gm = lvl[1][i]
            if not (np.isfinite(Gm) and Gm > 0):
                sc[l][i] = np.nan; continue
            gs = np.linspace(1, 1500, 6000); ps = np.polyval(c, np.sqrt(gs))
            k = np.argmin(np.abs(ps - lvl[0])); sc[l][i] = gs[k] / Gm
    return sc


def report(name, rows):
    a = np.array([(r[1], r[2], r[4]) for r in rows if np.isfinite(r[4])])
    print(f"\n== {name}   (n = {len(a)} pad-levels)")
    print("  level   med|err| kPa   med|err| %   RMSE kPa   bias kPa")
    for tg in EVAL:
        m = a[:, 0] == tg
        if not m.any():
            continue
        e = a[m, 2] - a[m, 1]
        print(f"  {tg:5.1f}     {np.median(np.abs(e)):5.2f}        {np.median(np.abs(e) / a[m, 1]) * 100:5.1f}      {np.sqrt(np.mean(e ** 2)):5.2f}     {np.mean(e):+5.2f}")
    e = a[:, 2] - a[:, 1]
    print(f"  ALL       {np.median(np.abs(e)):5.2f}        {np.median(np.abs(e) / a[:, 1]) * 100:5.1f}      {np.sqrt(np.mean(e ** 2)):5.2f}     {np.mean(e):+5.2f}")
    return [(name,) + r for r in rows]


out = []
x, y = [], []                      # baseline: one pooled curve for every pad (no per-pad calibration)
for l in INST1:
    for tg, pg, G in S(l):
        if 3 <= tg <= 20:
            for i in KEEP:
                if np.isfinite(G[i]) and G[i] > 0:
                    x.append(np.sqrt(G[i])); y.append(pg)
c0 = np.polyfit(x, y, 2)
out += report("0  NO per-pad calibration (pooled curve, install #1 -> #2,#3,#4,#6)",
              predict({i: c0 for i in KEEP}, ["L3I2", "L3I3", "L3I4", "L3I6"]))
coA = fit(["L2B2", "L2B3b", "L2B4"])
out += report("A  within install #1 (cal L2B2,B3b,B4 -> L2B5,L2B6b)", predict(coA, ["L2B5", "L2B6b"]))
coB = fit(INST1)
tgt = ["L3I2", "L3I3", "L3I4", "L3I6"]
out += report("B  across installs (cal install #1 -> #2,#3,#4,#6)", predict(coB, tgt))
rowsC = []
for k, l in MAIN.items():
    rowsC += predict(fit([v for kk, v in MAIN.items() if kk != k]), [l])
out += report("C  leave-one-install-out (cal 4 installs -> 5th)", rowsC)
sc = one_point_scale(coB, tgt)
out += report("D  across installs + one-point (10.5 kPa) per-pad rescale", predict(coB, tgt, sc))
with open(D / "analysis/cross_install_cal.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["scenario", "sweep", "level", "gauge_true", "pad", "p_pred"]); w.writerows(out)
