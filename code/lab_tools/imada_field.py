#!/usr/bin/env python3
"""3x3 IMADA field map (contact / chamber pressure) from the v2 runs (correct MPX).

  imada_field.py <session> [thickness.csv]

Per position and level: ratio = (F - F_zero)/A_disc / p_chamber, mean of 3 reps.
Prints the map per level, CV and max/min over the 9 positions (10-25 kPa).
With thickness.csv (pos,t1,t2 in mm, probe total height 6.05 mm) it also
regresses ratio vs probe protrusion (6.05 - mean t) and reports the
flush-corrected map (ratio at protrusion 0 using the common slope).
"""
import csv, sys
from pathlib import Path
import numpy as np

D = Path(sys.argv[1]); A = np.pi * (14.97 / 2) ** 2 * 1e-6
GRID = [["T1", "T3", "T5"], ["M1", "M3", "M5"], ["B1", "B3", "B5"]]
LEVELS = [5.0, 10.0, 15.0, 20.0, 25.0]


def ratios(pos):
    rows = list(csv.DictReader(open(D / "analysis" / f"imada_{pos}v2.csv")))
    t = np.array([float(r["t"]) for r in rows]); ph = [r["phase"] for r in rows]
    tg = np.array([float(r["target_gauge"]) if r["target_gauge"] != "nan" else np.nan for r in rows])
    g = np.array([float(r["gauge"]) for r in rows])
    F = np.array([float(r["imada_N"]) if r["imada_N"] else np.nan for r in rows])
    zm = np.array([p.startswith("zero") for p in ph]); Fz = np.nanmean(F[zm]); g = g - np.nanmean(g[zm])
    out = {}
    for lv in LEVELS:
        rr = []
        for rep in ("hold_r1", "hold_r2", "hold_r3"):
            m = np.array([p == rep for p in ph]) & (tg == lv)
            if m.sum() < 5: continue
            w = m & (t >= t[m].max() - 10)
            rr.append((np.nanmean(F[w]) - Fz) / A / 1000 / np.nanmean(g[w]))
        out[lv] = np.mean(rr) if rr else np.nan
    return out


R = {p: ratios(p) for row in GRID for p in row if (D / "analysis" / f"imada_{p}v2.csv").exists()}
for lv in LEVELS:
    M = np.array([[R.get(p, {}).get(lv, np.nan) for p in row] for row in GRID])
    v = M[np.isfinite(M)]
    print(f"\n{lv:4.0f} kPa  (cols: left 1 / centre 3 / right 5; rows T/M/B)")
    for name, row in zip("TMB", M): print(f"   {name}: " + "  ".join(f"{x:5.3f}" for x in row))
    print(f"   mean {v.mean():.3f}  CV {v.std(ddof=1)/v.mean()*100:.1f}%  max/min {v.max()/v.min():.3f}  (n={len(v)})")

if len(sys.argv) > 2:
    th = {r["pos"]: (float(r["t1"]) + float(r["t2"])) / 2 for r in csv.DictReader(open(sys.argv[2]))}
    ps = [p for p in R if p in th]
    prot = np.array([6.05 - th[p] for p in ps])
    print("\nprotrusion (mm):", {p: round(6.05 - th[p], 3) for p in ps})
    for lv in (10.0, 15.0, 20.0, 25.0):
        y = np.array([R[p][lv] for p in ps]); k, b = np.polyfit(prot, y, 1)
        res = y - (k * prot + b)
        print(f"{lv:4.0f} kPa: ratio = {b:.3f} + {k:.2f}/mm * protrusion   (r = {np.corrcoef(prot, y)[0,1]:.2f}); "
              f"flush-corrected CV {np.std(res + b, ddof=1)/b*100:.1f}%  max/min {(res+b).max()/(res+b).min():.3f}")
