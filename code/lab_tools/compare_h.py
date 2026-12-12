#!/usr/bin/env python3
"""Compare gap heights: per-level edge ratio and G_h / G_ref maps (physical view)."""
import csv, sys
import numpy as np
D = sys.argv[1]; labels = sys.argv[2].split(","); ref = sys.argv[3]
def load(lab):
    out = {}
    for r in csv.DictReader(open(f"{D}/analysis/{lab}_plateaus.csv")):
        if r["dir"] != "up": continue
        out[float(r["target_gauge"])] = np.array([float(r[f"G{i}"]) if r[f"G{i}"] else np.nan for i in range(35)]).reshape(5, 7)
    return out
M = {l: load(l) for l in labels}
rows = [0, 2, 3, 4]                     # r1 excluded (c6 short)
def edge(G):  # ends (c0, c6) vs middle (c2..c4), rows != r1
    g = G[rows]; return np.nanmean(g[:, [0, 6]]) / np.nanmean(g[:, 2:5])
def spread(G):  # CV of interior pads r0,r2,r3,r4 x c1..c5
    g = G[rows][:, 1:6]; return np.nanstd(g) / np.nanmean(g)
print("level  " + "  ".join(f"{l:>18s}" for l in labels) + "     (edge ratio | interior CV | median G)")
for p in (5.0, 10.0, 20.0, 30.0, 40.0):
    cells = []
    for l in labels:
        G = M[l].get(p)
        cells.append("        -" if G is None else f"{edge(G):5.2f} | {spread(G):4.2f} | {np.nanmedian(G[rows]):5.0f}")
    print(f"{p:5.1f}  " + "  ".join(f"{c:>18s}" for c in cells))
np.set_printoptions(linewidth=140, suppress=True)
for l in labels:
    if l == ref: continue
    for p in (20.0, 30.0):
        if p in M[l] and p in M[ref]:
            R = M[l][p] / M[ref][p]
            print(f"\n{l} / {ref} at {p} kPa (physical: rows c6..c0 top->bottom, cols r0..r4):")
            print(np.round(R[:, ::-1].T, 2))
