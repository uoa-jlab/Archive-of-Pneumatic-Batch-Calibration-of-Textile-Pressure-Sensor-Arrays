#!/usr/bin/env python3
"""Stand hold test: step to a load, keep it inside a band for HOLD_S, return, rest.

  run_hold.py <session> --pads r2c4,r3c2,r3c4 [--levels 10,20] [--hold 120] [--tag H2]

Indenter: d25 tray (2-layer dusted gel) + dome puck, pushed on the dome apex by the stand
head (A = 490.9 mm^2, tray+puck 0.19 N). Levels in kPa; target F = p*A - 0.19 N.
During the hold the stand keeps position and the force relaxes: the operator keeps
the force at or above the announced floor (target -2 %) by watching the gauge. Marks: "<tag> reached <pad> p=<p>", "<tag> holdend ...", "<tag> off ...".
Analysis: sensor vs time since "reached" (see HOLD1 analysis in the stage report).
"""
import argparse, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import rec
from run_weights import say, pad_zh
from run_stand import zta_now, zta_wait, locate

A_MM2, EXTRA_N = 490.9, 0.19

ap = argparse.ArgumentParser(); ap.add_argument("session")
ap.add_argument("--pads", default="r2c4,r3c2,r3c4"); ap.add_argument("--levels", default="10,20")
ap.add_argument("--hold", type=float, default=120); ap.add_argument("--rest", type=float, default=60)
ap.add_argument("--tag", default="H2"); A = ap.parse_args(); D = Path(A.session)
levels = [float(x) for x in A.levels.split(",")]
rec.mark(D, f"{A.tag} start hold pads={A.pads} levels={levels} hold={A.hold} rest={A.rest} A={A_MM2} extra_N={EXTRA_N}")
for pad in A.pads.split(","):
    locate(D, pad)
    say("把托盤中心對準這一格的 X，球冠墊塊放在托盤中央，壓頭對準球頂，停在大約一毫米上方。"
        "好了以後把手移開，我會等二十五秒再歸零。")
    time.sleep(25)
    off = zta_wait(D); rec.mark(D, f"{A.tag} offset {pad} {off:+.3f}")
    for p in levels:
        F = p * A_MM2 / 1000 - EXTRA_N; lo, hi = F * 0.98, F * 1.04
        say(f"加到 {F:.1f} 牛頓。保持的時候不要低於 {lo:.1f}。")
        while True:
            v = zta_now(D)
            if v is not None and abs(v - off) >= F - 0.05:
                break
            time.sleep(0.2)
        rec.mark(D, f"{A.tag} reached {pad} p={p} F={F:.3f}"); say("到了，開始計時。")
        t0 = time.time(); below = 0; last_say = 0; spoke = set()
        while (el := time.time() - t0) < A.hold:
            v = zta_now(D)
            if v is not None:
                f = abs(v - off)
                below = below + 1 if f < lo else 0      # operator watches the gauge; no spoken nudges
            for m in (60, 90):
                if el >= m and m not in spoke and m < A.hold:
                    spoke.add(m); say(f"{m} 秒。")
            time.sleep(0.25)
        rec.mark(D, f"{A.tag} holdend {pad} p={p}"); say("時間到，退回到零。")
        while True:
            v = zta_now(D)
            if v is not None and abs(v - off) < 0.05:
                break
            time.sleep(0.3)
        rec.mark(D, f"{A.tag} off {pad} p={p}")
        if p != levels[-1]:
            say(f"休息 {A.rest:.0f} 秒，壓頭停在球頂上方。"); time.sleep(A.rest)
    say(f"{pad_zh(pad)} 完成。把壓頭升高幾毫米，拿起托盤。")
    time.sleep(8)
rec.mark(D, f"{A.tag} done")
say(f"保持實驗 {A.tag} 全部完成。")
