#!/usr/bin/env python3
"""Contact pressure / chamber pressure from run_imada.py logs.

  analyze_imada.py <session> [pos ...]

Per position and level: IMADA force over the last 10 s of each hold minus the
unloaded zero (mean of zero_before/zero_after), contact pressure = F / A_disc
(A = pi*(14.97/2)^2 = 176.0 mm^2; also bounded with the 15.21 mm window,
i.e. half the 0.12 mm annulus -> +0.8%), ratio = p_contact / p_chamber.
"""
import csv, sys, glob
from pathlib import Path
import numpy as np

D = Path(sys.argv[1])
A_DISC = np.pi * (14.97 / 2) ** 2          # mm^2
A_HALFGAP = np.pi * ((14.97 + 15.21) / 4) ** 2
files = sorted(glob.glob(str(D / "analysis" / "imada_*.csv")))
pos = sys.argv[2:] or [Path(f).stem[6:] for f in files]
print(f"A_disc {A_DISC:.1f} mm2 (half-gap bound {A_HALFGAP:.1f}, +{(A_HALFGAP/A_DISC-1)*100:.1f}%)")
for p in pos:
    rows = list(csv.DictReader(open(D / "analysis" / f"imada_{p}.csv")))
    t = np.array([float(r["t"]) for r in rows]); ph = [r["phase"] for r in rows]
    tg = np.array([float(r["target_gauge"]) if r["target_gauge"] != "nan" else np.nan for r in rows])
    gg = np.array([float(r["gauge"]) for r in rows])
    F = np.array([float(r["imada_N"]) if r["imada_N"] else np.nan for r in rows])
    zm = np.array([x.startswith("zero") for x in ph])
    z = np.nanmean(F[zm])
    gz = np.nanmean(gg[zm]); gg = gg - gz          # MPX zero drifts ~0.1 kPa day to day
    print(f"\n== {p}: IMADA zero {z:+.3f} N, MPX zero offset {gz:+.3f} kPa (vs 3.426)")
    print("  level | reps | p_chamber kPa | F N (mean±sd over reps) | p_contact kPa | ratio")
    for lv in sorted(set(tg[[x.startswith("hold") for x in ph]])):
        per = []
        for rep in sorted({x for x in ph if x.startswith("hold")}):
            m = np.array([x == rep for x in ph]) & (tg == lv)
            if m.sum() < 5: continue
            tm = t[m]; w = m & (t >= tm.max() - 10)
            per.append((np.nanmean(gg[w]), np.nanmean(F[w]) - z))
        if not per: continue
        pc = np.array([a for a, _ in per]); f = np.array([b for _, b in per])
        pk = f / (A_DISC * 1e-6) / 1000
        print(f"  {lv:5.1f} | {len(per)} | {pc.mean():6.2f} | {f.mean():6.3f} ± {f.std(ddof=1) if len(f)>1 else 0:.3f} | {pk.mean():6.2f} | {np.mean(pk/pc):.3f} ± {np.std(pk/pc, ddof=1) if len(f)>1 else 0:.3f}")
