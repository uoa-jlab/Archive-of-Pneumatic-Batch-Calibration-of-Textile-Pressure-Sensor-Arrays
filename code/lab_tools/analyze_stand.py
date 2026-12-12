#!/usr/bin/env python3
"""Force-stand steps -> applied pressure (measured force / area) vs pressure read back
through each pad's pneumatic curve.

  analyze_stand.py <session> <ref_label>[,<ref_label>...] <tag> [--area 490.9]

For every "<tag> on <pad> rep<k> p=<p> F=<F>" mark: window [t+5, t+15] s (same as the
pneumatic plateaus). Applied p = median |ZTA - offset| / area in the window (the stand
holds position, so the force relaxes a little -- the measured value is used). Sensor:
zero = median of the 10 s before the level's ramp started (last "off"/"offset" mark),
mV -> G (Rfb 8.2k quadratic), G -> gauge via the reference sweeps' plateaus.
Writes analysis/stand_<tag>.csv.
"""
import argparse, csv, json
from pathlib import Path
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("refs"); ap.add_argument("tag")
ap.add_argument("--area", type=float, default=490.9); A = ap.parse_args()
D = Path(A.session)
f1 = json.load(open(D / "analysis/r01b_adc1_fit.json")); f2 = json.load(open(D / "analysis/r01b_adc2_fit.json"))
ev = [(float(r[0]), r[1]) for r in list(csv.reader(open(D / "events.csv")))[1:] if r[1].startswith(A.tag + " ")]
t0, t1 = ev[0][0] - 20, ev[-1][0] + 20

T, V = [], []
with open(D / "stream.csv", "rb") as f:
    f.seek(0, 2); size = f.tell(); off = size
    while off > 0:
        off = max(0, off - 20_000_000); f.seek(off); f.readline(); x = f.readline().split(b",")
        if x and x[0][:1].isdigit() and float(x[0]) < t0:
            break
    f.seek(off); f.readline()
    for ln in f:
        x = ln.split(b",")
        if len(x) >= 38 and x[0][:1].isdigit() and t0 <= float(x[0]) <= t1:
            T.append(float(x[0])); V.append([float(v) for v in x[3:38]])
T = np.array(T); V = np.array(V)
Z = np.array([(float(r[0]), float(r[1])) for r in list(csv.reader(open(D / "zta.csv")))[1:] if r[0][:1].isdigit() and t0 <= float(r[0]) <= t1])

ref = {}
for lab in A.refs.split(","):
    for r in csv.DictReader(open(D / f"analysis/{lab}_plateaus.csv")):
        for i in range(35):
            if r[f"G{i}"]:
                ref.setdefault(i, []).append((float(r[f"G{i}"]), float(r["gauge_mean"])))


def g2p(i, g):
    a = np.array(sorted(ref[i])); return float(np.interp(g, a[:, 0], a[:, 1]))


def dv2g(i, dv):
    c1, c2 = (f1["c1"], f1["c2"]) if i < 21 else (f2["c1"], f2["c2"])
    return (-c1 + np.sqrt(max(c1 ** 2 + 4 * c2 * dv, 0))) / (2 * c2)


rows = []; offset = 0.0; t_rest = t_off0 = None
print("pad   rep  p_target  F_N    p_applied  dV_mV   G_uS  p_pneu  ratio  maxnb_mV")
for t, l in ev:
    w = l.split()
    if w[1] == "offset":
        offset = float(w[3]); t_rest = t_off0 = t; continue
    if w[1] == "off":
        t_rest = t; continue
    if w[1] != "on":
        continue
    pad, rep, pt = w[2], int(w[3][3:]), float(w[4][2:])
    i = int(pad[1]) * 7 + int(pad[3])
    # zero: 10 s before the offset mark (the head is ~1 mm above, nothing touches), else the
    # end of the 30 s rest after the previous level (before the next prompt)
    zz = V[(T > t_rest - 10) & (T < t_rest)] if t_rest == t_off0 else V[(T > t_rest + 20) & (T < t_rest + 29)]
    z = np.median(zz, 0)
    on = np.median(V[(T > t + 5) & (T < t + 15)], 0)
    F = float(np.median(np.abs(Z[(Z[:, 0] > t + 5) & (Z[:, 0] < t + 15), 1] - offset)))
    pa = F / A.area * 1000
    d = on - z; g = dv2g(i, d[i]); pp = g2p(i, g)
    nb = d.copy(); nb[i] = -1e9; nb[7:14] = -1e9
    rows.append((pad, rep, pt, F, pa, d[i], g, pp, pp / pa, nb.max()))
    print(f"{pad} {rep:4d}   {pt:6.1f}  {F:5.2f}   {pa:6.2f}   {d[i]:6.0f}  {g:6.1f}  {pp:6.2f}  {pp / pa:5.2f}   {nb.max():5.0f}")
with open(D / f"analysis/stand_{A.tag}.csv", "w", newline="") as f:
    wr = csv.writer(f); wr.writerow(["pad", "rep", "p_target", "F_N", "p_applied_kpa", "dV_mV", "G_uS", "p_pneumatic_kpa", "ratio", "max_neighbour_mV"])
    wr.writerows(rows)
