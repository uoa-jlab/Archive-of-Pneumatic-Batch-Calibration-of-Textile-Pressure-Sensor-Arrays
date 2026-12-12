#!/usr/bin/env python3
"""Continuous force ramp on the stand -> sensor response vs applied pressure for one pad.

  analyze_ramp.py <session> <LABEL> <pad> [--area 490.9] [--extra-n 0.17] [--refs L3I6w,L3I6]

Uses the "<LABEL> start" / "<LABEL> end" marks, zta.csv and stream.csv. Zero = frames with
F < 0.05 N before the ramp (falls back to all F < 0.05 N frames). Applied p = (F + extra_n)/A.
Bins by force; mV -> G (Rfb 8.2k quadratic) -> pressure via that pad's pneumatic plateaus.
"""
import argparse, csv, json
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("label"); ap.add_argument("pad")
ap.add_argument("--area", type=float, default=490.9); ap.add_argument("--extra-n", type=float, default=0.0)
ap.add_argument("--refs", default="L3I6w,L3I6"); A = ap.parse_args()
D = Path(A.session); i = int(A.pad[1]) * 7 + int(A.pad[3])
ev = [(float(r[0]), r[1]) for r in list(csv.reader(open(D / "events.csv")))[1:]]
ts = [t for t, l in ev if l.startswith(A.label + " start")][-1]; te = [t for t, l in ev if l.startswith(A.label + " end")][-1]
with open(D / "stream.csv", "rb") as f:
    f.seek(0, 2); f.seek(max(0, f.tell() - 15_000_000)); L = f.read().decode(errors="ignore").splitlines()[1:]
T, V = [], []
for ln in L:
    x = ln.split(",")
    if len(x) >= 38 and x[0][:1].isdigit() and ts - 60 < float(x[0]) < te + 5:
        T.append(float(x[0])); V.append([float(v) for v in x[3:38]])
T = np.array(T); V = np.array(V)
Z = np.array([(float(r[0]), float(r[1])) for r in list(csv.reader(open(D / "zta.csv")))[1:] if r[0][:1].isdigit() and ts - 60 < float(r[0]) < te + 5])
Fi = np.abs(np.interp(T, Z[:, 0], Z[:, 1]))
m0 = (Fi < 0.05) & (T < ts + 3)
z0 = np.median(V[m0 if m0.sum() > 30 else Fi < 0.05], 0)
fit = json.load(open(D / ("analysis/r01b_adc1_fit.json" if i < 21 else "analysis/r01b_adc2_fit.json"))); c1, c2 = fit["c1"], fit["c2"]
ref = np.array(sorted([(float(r[f"G{i}"]), float(r["gauge_mean"])) for lab in A.refs.split(",")
                       for r in csv.DictReader(open(D / f"analysis/{lab}_plateaus.csv")) if r[f"G{i}"]]))
print(f"{A.label} {A.pad}: zero frames {m0.sum()}, zero {z0[i]:.0f} mV, peak F {Fi.max():.2f} N")
print(" F_N  p_app | dV_mV   G_uS  p_pneu  ratio | max neighbour")
edges = np.arange(0.5, Fi.max() + 0.6, 0.6)
for lo, hi in zip(edges[:-1], edges[1:]):
    m = (Fi >= lo) & (Fi < hi) & (T > ts)
    if m.sum() < 5:
        continue
    F = np.median(Fi[m]); d = np.median(V[m], 0) - z0
    g = (-c1 + np.sqrt(max(c1 ** 2 + 4 * c2 * d[i], 0))) / (2 * c2); pp = np.interp(g, ref[:, 0], ref[:, 1])
    pa = (F + A.extra_n) / A.area * 1000
    nb = d.copy(); nb[i] = -1e9; nb[7:14] = -1e9; j = int(nb.argmax())
    print(f"{F:5.2f} {pa:5.1f} | {d[i]:6.0f} {g:6.1f}  {pp:5.1f}  {pp / pa:4.2f} | r{j // 7}c{j % 7} {d[j]:4.0f}   n={m.sum()}")
