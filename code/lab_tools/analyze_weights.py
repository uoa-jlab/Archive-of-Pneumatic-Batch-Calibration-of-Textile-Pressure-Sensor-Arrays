#!/usr/bin/env python3
"""Dead-weight placements -> pressure via each pad's own pneumatic curve (same install).

  analyze_weights.py <session> <ref_label>[,<ref_label>...] <tag> [<tag> ...]

For every "<tag> on <pad> <tray> <m> rep<k> p=<p>" mark: zero = median [t-4, t-1] s,
loaded = median [t+5, t+15] s (same window as the pneumatic plateaus); mV -> G with the
Rfb 8.2k quadratic (rows 0-2 ADC1, 3-4 ADC2); G -> gauge by interpolating that pad's
plateaus in the reference sweeps. Prints one line per placement and a per-pad summary
(rep1 = warm-up, excluded). Writes analysis/weights_<tags>.csv.
"""
import csv, json, sys
from pathlib import Path
import numpy as np

D = Path(sys.argv[1]); refs = sys.argv[2].split(","); tags = sys.argv[3:]
f1 = json.load(open(D / "analysis/r01b_adc1_fit.json")); f2 = json.load(open(D / "analysis/r01b_adc2_fit.json"))
ev = [(float(r[0]), r[1]) for r in list(csv.reader(open(D / "events.csv")))[1:]]
ons = [(t, l) for t, l in ev if any(l.startswith(f"{g} on ") for g in tags)]
t0, t1 = ons[0][0] - 10, ons[-1][0] + 20

T, V = [], []                      # read only the needed time span from the file tail
with open(D / "stream.csv", "rb") as f:
    f.seek(0, 2); size = f.tell(); step = 20_000_000; off = size
    while off > 0:
        off = max(0, off - step); f.seek(off); f.readline()
        x = f.readline().split(b",")
        if x and x[0][:1].isdigit() and float(x[0]) < t0:
            break
    f.seek(off); f.readline()
    for ln in f:
        x = ln.split(b",")
        if len(x) >= 38 and x[0][:1].isdigit():
            t = float(x[0])
            if t0 <= t <= t1:
                T.append(t); V.append([float(v) for v in x[3:38]])
T = np.array(T); V = np.array(V)

ref = {}
for lab in refs:
    for r in csv.DictReader(open(D / f"analysis/{lab}_plateaus.csv")):
        for i in range(35):
            if r[f"G{i}"]:
                ref.setdefault(i, []).append((float(r[f"G{i}"]), float(r["gauge_mean"])))


def g2p(i, g):
    a = np.array(sorted(ref[i])); return float(np.interp(g, a[:, 0], a[:, 1]))


def dv2g(i, dv):
    c1, c2 = (f1["c1"], f1["c2"]) if i < 21 else (f2["c1"], f2["c2"])
    return (-c1 + np.sqrt(max(c1 ** 2 + 4 * c2 * dv, 0))) / (2 * c2)


rows = []
print("tag   pad   m_g  rep  p_applied  dV_mV    G_uS  p_pneu  ratio")
for t, l in ons:
    tag, _, pad, tray, m, rep, p = l.split()[:7]
    i = int(pad[1]) * 7 + int(pad[3]); pa = float(p[2:])
    z = np.median(V[(T > t - 4) & (T < t - 1), i]); on = np.median(V[(T > t + 5) & (T < t + 15), i])
    g = dv2g(i, on - z); pp = g2p(i, g)
    rows.append((tag, pad, int(m), int(rep[3:]), pa, on - z, g, pp, pp / pa))
    print(f"{tag:5s} {pad} {m:>5s}  {rep[3:]:>3s}   {pa:6.2f}  {on - z:6.0f}  {g:6.1f}  {pp:6.2f}  {pp / pa:5.2f}")
with open(D / f"analysis/weights_{'_'.join(tags)}.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["tag", "pad", "mass_g", "rep", "p_applied_kpa", "dV_mV", "G_uS", "p_pneumatic_kpa", "ratio"])
    w.writerows(rows)
print("\nper pad x level, reps >= 2 (rep1 = warm-up):  mean ratio, CV of p_pneu")
for pad in dict.fromkeys(r[1] for r in rows):
    for m in (500, 1000):
        s = [r for r in rows if r[1] == pad and r[2] == m and r[3] >= 2]
        if s:
            pp = np.array([r[7] for r in s]); pa = s[0][4]
            print(f"  {pad} {m:5d} g ({pa:5.2f} kPa): p_pneu {pp.mean():5.2f} kPa  ratio {pp.mean() / pa:4.2f}  CV {pp.std(ddof=1) / pp.mean() * 100 if len(pp) > 1 else 0:4.1f}%  n={len(pp)}")
