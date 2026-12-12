#!/usr/bin/env python3
"""L3 install repeatability: compare per-install sweeps from analysis/<label>_plateaus.csv.

  compare_l3.py <session> <label> [<label> ...]     (run analyze_sweep.py on each label first)

Pads used: rows 0,2,3,4 (r1 excluded: r1c6 short leaks into the whole row); a pad
that is NaN (clipped) in any run at a level is dropped at that level for all runs.
Prints per level: field-median G per run, CV across runs of the field median, and
the median over pads of each pad's CV across runs (install-to-install per pad).
"""
import csv, sys
from pathlib import Path
import numpy as np

D = Path(sys.argv[1]); labels = sys.argv[2:]
KEEP = np.array([r != 1 for r in range(5) for c in range(7)])


def load(label):
    out = {}
    for r in csv.DictReader(open(D / f"analysis/{label}_plateaus.csv")):
        if r["dir"] != "up":
            continue
        out[float(r["target_gauge"])] = (float(r["gauge_mean"]),
                                         np.array([float(r[f"G{i}"]) if r[f"G{i}"] else np.nan for i in range(35)]))
    return out


runs = {l: load(l) for l in labels}
levels = sorted(set.intersection(*[set(v) for v in runs.values()]))
print("level  " + "  ".join(f"{l:>8s}" for l in labels) + "   CVmed%  padCV%  npads   gauge range")
for g in levels:
    M = np.array([runs[l][g][1] for l in labels])
    ok = KEEP & np.all(np.isfinite(M), 0) & np.all(M > 0, 0)
    M = M[:, ok]
    med = np.median(M, 1)
    pad_cv = np.median(M.std(0, ddof=1) / M.mean(0)) * 100
    gs = [runs[l][g][0] for l in labels]
    print(f"{g:5.1f}  " + "  ".join(f"{m:8.1f}" for m in med)
          + f"   {med.std(ddof=1) / med.mean() * 100:6.1f}  {pad_cv:6.1f}  {ok.sum():5d}   {min(gs):.2f}-{max(gs):.2f}")

for g in (10.5, 20.0):
    if g not in levels:
        continue
    print(f"\nrelative map (G / field median) at {g} kPa, per run; r1 masked:")
    for l in labels:
        G = runs[l][g][1].copy(); G[~KEEP] = np.nan
        print(f"  {l}:"); print(np.round(G / np.nanmedian(G), 2).reshape(5, 7))
