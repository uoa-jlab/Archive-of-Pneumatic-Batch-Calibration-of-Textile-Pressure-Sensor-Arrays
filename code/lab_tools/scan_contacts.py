#!/usr/bin/env python3
"""Scan sweeps for FPC contact faults (intermittent line = a whole column or row glitching).

  scan_contacts.py <session> <label> [<label> ...]

For every "<label> hold/end" plateau window (last 10 s): per pad, glitch fraction = share of
frames deviating from the window median by > max(25 mV, 25 %) (only pads whose median is
> 40 mV above their zero). A contact fault on a select line (column c, D-pin) or read line
(row r) shows up as several pads of the same column/row glitching together, and as
plateau medians that break the pad's own monotonic G(p). Prints per sweep: worst column
and row glitch fractions and the number of non-monotonic steps per column.
Reference: L3I5 (install #5) had an intermittent c6.
"""
import csv, sys
from pathlib import Path
import numpy as np

D = Path(sys.argv[1]); labels = sys.argv[2:]
ev = [(float(r[0]), r[1]) for r in list(csv.reader(open(D / "events.csv")))[1:]]


def read(t0, t1):
    with open(D / "stream.csv", "rb") as f:
        f.seek(0, 2); lo, hi = 0, f.tell()
        while hi - lo > 2_000_000:
            mid = (lo + hi) // 2; f.seek(mid); f.readline(); x = f.readline().split(b",")
            try:
                t = float(x[0])
            except ValueError:
                lo = mid; continue
            lo, hi = (mid, hi) if t < t0 else (lo, mid)
        f.seek(lo); f.readline(); T, V = [], []
        for ln in f:
            x = ln.split(b",")
            if len(x) < 38 or not x[0][:1].isdigit():
                continue
            t = float(x[0])
            if t > t1:
                break
            if t >= t0:
                T.append(t); V.append([float(v) for v in x[3:38]])
    return np.array(T), np.array(V)


print("sweep     worst-col glitch  worst-row glitch  non-monotonic steps per column c0..c6 (rows 0,2,3,4)")
for lab in labels:
    le = [(t, l[len(lab) + 1:]) for t, l in ev if l.startswith(lab + " ")]
    zs = [t for t, l in le if l == "zero before sweep"]
    ends = [(t, l) for t, l in le if l.startswith("end up ")]
    if not zs or not ends:
        print(f"{lab:9s} (no sweep marks)"); continue
    T, V = read(zs[-1] - 12, ends[-1][0] + 1)
    V0 = np.median(V[(T > zs[-1] - 10) & (T < zs[-1])], 0)
    gl = np.zeros(35); nwin = np.zeros(35); med = []
    for t, l in ends:
        m = (T > t - 10) & (T < t)
        w = V[m]; md = np.median(w, 0); med.append(md)
        act = md - V0 > 40
        dev = np.abs(w - md) > np.maximum(25, 0.25 * (md - V0))
        gl[act] += dev[:, act].mean(0); nwin[act] += 1
    frac = np.where(nwin > 0, gl / np.maximum(nwin, 1), 0)
    M = np.array(med) - V0
    col = [np.mean([frac[r * 7 + c] for r in (0, 2, 3, 4)]) for c in range(7)]
    row = [np.mean([frac[r * 7 + c] for c in range(7)]) for r in range(5)]
    nonmono = []
    for c in range(7):
        k = 0
        for r in (0, 2, 3, 4):
            s = M[:, r * 7 + c]; s = s[s > 40]
            k += int(np.sum(np.diff(s) < -0.15 * s[:-1]))       # drop >15 % while pressure rises
        nonmono.append(k)
    jc, jr = int(np.argmax(col)), int(np.argmax(row))
    print(f"{lab:9s}  c{jc} {col[jc] * 100:5.1f}%        r{jr} {row[jr] * 100:5.1f}%        {nonmono}")
