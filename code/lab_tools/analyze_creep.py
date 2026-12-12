import sys, csv, json, numpy as np
from pathlib import Path
sys.path.insert(0, "."); import rec
D = Path("../exp_data/20260924_session")
f1 = json.load(open(D/"analysis/r01b_adc1_fit.json")); f2 = json.load(open(D/"analysis/r01b_adc2_fit.json"))
C1 = np.array([f1["c1"]]*21+[f2["c1"]]*14); C2 = np.array([f1["c2"]]*21+[f2["c2"]]*14); CLIP = np.array([3150.]*21+[3100.]*14)
ev = {l: float(t) for t, l in list(csv.reader(open(D/"events.csv")))[1:]}
def G(V, V0):
    dv = V - V0; c1, c2 = C1, C2
    g = np.where(np.abs(c2) > 0, (c1 - np.sqrt(np.maximum(c1**2 + 4*c2*dv, 0))) / (-2*c2), dv/c1)
    g[V >= CLIP] = np.nan; return g
for L in ("CRB10", "CRB20"):
    ts, te, rs, re_ = ev[f"{L} creep start {L[3:]}.0"], ev[f"{L} creep end"], ev[f"{L} recovery start"], ev[f"{L} recovery end"]
    tz = ev["HYB zero after sweep" if L == "CRB10" else "L2B6b zero after sweep"]; z = rec.load_stream(D, tz - 10, tz); V0 = np.median(z[:, 1:], 0)
    a = rec.load_stream(D, ts, re_); t = a[:, 0]
    g = G(a[:, 1:], V0); med = np.nanmedian(g, 1)
    def at(t0, w=5): m = (t >= t0 - w/2) & (t <= t0 + w/2); return np.nanmedian(med[m])
    g10, g60, gend = at(ts + 20), at(ts + 60), at(te - 3)
    r10, r60, rend = at(rs + 10), at(rs + 60), at(re_ - 3)
    print(f"{L}: hold G(20s)={g10:.1f} G(60s)={g60:.1f} G(300s)={gend:.1f} uS -> creep 20s->300s {100*(gend/g10-1):+.1f}%, 60s->300s {100*(gend/g60-1):+.1f}%")
    print(f"      recovery residual G: 10s {r10:.2f}  60s {r60:.2f}  300s {rend:.2f} uS  ({100*rend/gend:.2f}% of end-of-hold)")
