#!/usr/bin/env python3
"""Stand hold tests -> ratio (pressure read back through the pad's pneumatic curve / applied)
versus time since the load was reached.

  analyze_hold.py <session> <tag> [--refs L3I6w,L3I6] [--refs2 PW1] [--area 490.9] [--extra-n 0.19]

Marks used: "<tag> offset <pad> <off>", "<tag> reached <pad> p=<p> ...", "<tag> holdend <pad> p=<p>".
Zero = sensor frames with |F - offset| < 0.05 N in the 20 s before "reached" (fallback: the
10 s before the offset mark). Applied p = (|ZTA - offset| + extra_n) / A, median of each window.
"""
import argparse, csv, json
from pathlib import Path
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("tag")
ap.add_argument("--refs", default="L3I6w,L3I6"); ap.add_argument("--refs2", default="PW1")
ap.add_argument("--area", type=float, default=490.9); ap.add_argument("--extra-n", type=float, default=0.19)
A = ap.parse_args(); D = Path(A.session)
ev = [(float(r[0]), r[1]) for r in list(csv.reader(open(D / "events.csv")))[1:] if r[1].startswith(A.tag + " ")]
t0, t1 = ev[0][0] - 60, ev[-1][0] + 10
T, V = [], []
with open(D / "stream.csv", "rb") as f:
    f.seek(0, 2); lo, hi = 0, f.tell()
    while hi - lo > 2_000_000:
        mid = (lo + hi) // 2; f.seek(mid); f.readline(); x = f.readline().split(b",")
        try:
            t = float(x[0])
        except ValueError:
            lo = mid; continue
        if t < t0:
            lo = mid
        else:
            hi = mid
    f.seek(lo); f.readline()
    for ln in f:
        x = ln.split(b",")
        if len(x) < 38 or not x[0][:1].isdigit():
            continue
        t = float(x[0])
        if t > t1:
            break
        if t >= t0:
            T.append(t); V.append([float(v) for v in x[3:38]])
T = np.array(T); V = np.array(V)
Z = np.array([(float(r[0]), float(r[1])) for r in list(csv.reader(open(D / "zta.csv")))[1:] if r[0][:1].isdigit() and t0 <= float(r[0]) <= t1])
f1 = json.load(open(D / "analysis/r01b_adc1_fit.json")); f2 = json.load(open(D / "analysis/r01b_adc2_fit.json"))


def curve(i, labs):
    return np.array(sorted([(float(r[f"G{i}"]), float(r["gauge_mean"])) for lab in labs.split(",")
                            for r in csv.DictReader(open(D / f"analysis/{lab}_plateaus.csv")) if r[f"G{i}"]]))


off = {}; t_off = {}
for t, l in ev:
    w = l.split()
    if w[1] == "offset":
        off[w[2]] = float(w[3]); t_off[w[2]] = t
print(f"{A.tag}: ratio = p_pneumatic / p_applied, windows of 5 s after 'reached'")
for t, l in ev:
    w = l.split()
    if w[1] != "reached":
        continue
    pad, p = w[2], float(w[3][2:]); i = int(pad[1]) * 7 + int(pad[3]); o = off[pad]
    te = [tt for tt, ll in ev if ll.startswith(f"{A.tag} holdend {pad} p={w[3][2:]}")]
    if not te:
        print(f"\n {pad} @ {p:g} kPa: hold still running"); continue
    tend = te[0]
    Fi = np.abs(np.interp(T, Z[:, 0], Z[:, 1]) - o)
    mz = (T > t - 25) & (T < t - 2) & (Fi < 0.05)
    z = np.median(V[mz] if mz.sum() > 30 else V[(T > t_off[pad] - 10) & (T < t_off[pad])], 0)
    c1, c2 = (f1["c1"], f1["c2"]) if i < 21 else (f2["c1"], f2["c2"])
    R1, R2 = curve(i, A.refs), curve(i, A.refs2)
    print(f"\n {pad} @ {p:g} kPa   (zero {z[i]:.0f} mV, hold {tend - t:.0f} s)")
    print("   t_s   F_N  p_app  dV_mV   G_uS   p1   ratio1   p2   ratio2")
    for a in [0, 5, 10, 20, 30, 45, 60, 90, 110]:
        m = (T > t + a) & (T < t + a + 5)
        if not m.any() or t + a + 5 > tend + 1:
            continue
        F = np.median(Fi[m]); d = np.median(V[m, i]) - z[i]; pa = (F + A.extra_n) / A.area * 1000
        g = (-c1 + np.sqrt(max(c1 ** 2 + 4 * c2 * d, 0))) / (2 * c2)
        p1 = np.interp(g, R1[:, 0], R1[:, 1]); p2 = np.interp(g, R2[:, 0], R2[:, 1])
        print(f"  {a:4d}  {F:5.2f} {pa:5.1f}  {d:6.0f} {g:6.1f}  {p1:5.1f}  {p1 / pa:5.2f}  {p2:5.1f}  {p2 / pa:5.2f}")
