#!/usr/bin/env python3
"""Preload-effect / break-in analysis of the 40 kPa cycles in a session.

For every "C cycle k up" .. "C cycle k down" window, take the last 8 s of the
40 kPa hold: per-pad median (mV minus the pre-run zero), chamber gauge mean and
ripple. Also the per-pad zero right after each leak-down. Prints the 5x7 map of
cycle 1 and a per-cycle summary; writes analysis/cycles.csv.

GPIO45 (c6) leak correction is applied in conductance space with the 01 fits.
"""
import csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import rec

D = Path(sys.argv[1]); RUN = sys.argv[2] if len(sys.argv) > 2 else "run2"
Z = 3.426
fit1 = json.load(open(D / "analysis/r01_adc1_fit.json")); fit2 = json.load(open(D / "analysis/r01_adc2_fit.json"))
B = np.array([fit1["b_mV_per_S"]] * 21 + [fit2["b_mV_per_S"]] * 14)   # rows 0-2 ADC1, 3-4 ADC2
R11 = 10.0e3

ev = [(float(r[0]), r[1]) for r in list(csv.reader(open(D / "events.csv")))[1:]]
t_run = [t for t, l in ev if l.startswith(RUN)][-1]
ev = [(t, l) for t, l in ev if t >= t_run]
pr = np.array([[float(r[0]), float(r[1])] for r in list(csv.reader(open(D / "pressure.csv")))[1:] if r[0]])

s0 = [t for t, l in ev if l.startswith("S2 first inflation start")][0]
zero = np.median(rec.load_stream(D, s0 - 10, s0)[:, 1:], 0)


def to_G(mv, zero_mv):
    """mV -> conductance above each pad's own zero (S), GPIO45 leak removed."""
    g = (mv - zero_mv) / B
    g6 = np.clip(g.reshape(5, 7)[:, 6], 1e-9, None)
    leak = 1.0 / (1.0 / g6 + R11)                     # per row, from c6's own reading
    out = g.reshape(5, 7).copy(); out[:, :6] -= leak[:, None]
    return out.ravel()


ups = {int(l.split()[2]): t for t, l in ev if l.startswith("C cycle") and l.endswith("up gauge40")}
downs = {int(l.split()[2]): t for t, l in ev if l.startswith("C cycle") and l.endswith("down")}
rows = []
for k in sorted(downs):
    t1 = downs[k]
    a = rec.load_stream(D, t1 - 8, t1)
    mv = np.median(a[:, 1:], 0)
    p = pr[(pr[:, 0] >= t1 - 8) & (pr[:, 0] <= t1), 1] - Z
    nxt = ups.get(k + 1)
    z = np.median(rec.load_stream(D, nxt - 3, nxt)[:, 1:], 0) if nxt else None
    G = to_G(mv, zero)
    rows.append((k, p.mean(), p.max() - p.min(), mv, G, z))

np.set_printoptions(linewidth=150, suppress=True)
k, pm, rip, mv, G, z = rows[0]
print(f"cycle 1 @ {pm:.2f} kPa gauge (ripple {rip:.2f}): mV above zero"); print(np.round(mv - zero).reshape(5, 7))
print("clipped pads (ADC1>=3150 / ADC2>=3100 mV):", int(((mv[:21] >= 3150).sum() + (mv[21:] >= 3100).sum())))
print("G (uS) after GPIO45 correction:"); print(np.round(G * 1e6, 1).reshape(5, 7))
print("\ncycle  gauge  ripple  meanG_uS  G/G_cycle10   zero_shift_mV(mean,max)")
Gl = rows[-1][4]
for k, pm, rip, mv, G, z in rows:
    zs = (z - zero) if z is not None else None
    zs_txt = f"{zs.mean():6.1f} {zs.max():6.1f}" if zs is not None else "   -"
    print(f"{k:5d}  {pm:5.2f}  {rip:5.2f}  {G.mean()*1e6:8.2f}  {np.median(G/Gl):8.3f}   {zs_txt}")
with open(D / f"analysis/cycles_{RUN}.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["cycle", "gauge_kpa", "ripple_kpa", *[f"G{i}_uS" for i in range(35)]])
    for k, pm, rip, mv, G, z in rows:
        w.writerow([k, f"{pm:.3f}", f"{rip:.3f}", *[f"{g*1e6:.3f}" for g in G]])
