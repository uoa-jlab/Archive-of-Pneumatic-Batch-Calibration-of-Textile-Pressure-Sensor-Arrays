#!/usr/bin/env python3
"""Voice-guided force-stand test: sensor out of the chamber, on the IMADA stand.

  run_stand.py <session> --pads r2c2,... [--levels 5,6,8,10.5,13.5,16.5,20] [--reps 2] [--tag S1]

Needs zta_log.py running (writes <session>/zta.csv) and rec.py (stream.csv).
Indenter (default) = a gel pad stuck on the stand rod's 16.12 mm flat head (A = 204.1 mm^2);
--area/--tray-n for other indenters (e.g. d25 tray: 491, 0.170). Total force =
|ZTA - offset| + tray weight; the target for each level is p * A.
Per level: say "加到 X 牛頓" -> operator jogs down while watching the gauge -> when the
force is within TOL for 1 s: say "停", mark "<tag> on <pad> rep<k> p=<target>" ->
hold HOLD_S (position hold; force may relax, analysis uses the measured force) ->
say "退回" -> operator raises until force < 0.05 N -> mark off -> REST_S.
"""
import argparse, csv, subprocess, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import rec
from run_weights import say, now, pad_idx, pad_zh

A_MM2, TRAY_N = 204.1, 0.0     # default indenter: gel pad on the stand rod's 16.12 mm flat head
TOL = 0.03          # +-3 % of target, but never tighter than the gauge resolution (0.1 N)
HOLD_S, REST_S = 20.0, 30.0


def zta_now(D, sec=0.6):
    with open(D / "zta.csv", "rb") as f:
        f.seek(0, 2); f.seek(max(0, f.tell() - 20000)); L = f.read().decode(errors="ignore").splitlines()[1:]
    t_min = time.time() - sec; v = []
    for ln in L:
        x = ln.split(",")
        if len(x) >= 2 and x[0][:1].isdigit() and float(x[0]) >= t_min:
            v.append(float(x[1]))
    return float(np.median(v)) if v else None


def zta_wait(D):
    while (v := zta_now(D)) is None:
        time.sleep(0.2)
    return v


def locate(D, pad):
    i = pad_idx(pad)
    say(f"下一格是 {pad_zh(pad)}。請用手指輕按一下那一格的位置。")
    while True:
        z = now(D, 2); t0 = time.time(); hit = None
        while time.time() - t0 < 120:
            d = now(D) - z
            if d.max() > 60:
                hit = int(d.argmax()); break
            time.sleep(0.2)
        if hit is None:
            say("沒有偵測到按壓，再按一次。"); continue
        if hit == i:
            say("對，就是這一格。"); break
        say(f"這是 R {hit // 7}，C {hit % 7}，不是這一格。")
        while (now(D) - z).max() > 30:
            time.sleep(0.2)
    while (now(D) - z).max() > 15:
        time.sleep(0.2)


def run_auto(D, pads, levels, reps, tag):
    """EMX-FA cycle mode "load keep": the stand itself goes down to the set load, keeps it
    for its timer (20 s) and returns. Per level the operator only dials the load and presses
    start; this watches the gauge: on = force within tol for 1 s, lift = force falls below
    half the target, off = force < 0.05 N."""
    rec.mark(D, f"{tag} start stand-AUTO(load keep) pads={','.join(pads)} levels={levels} reps={reps} A={A_MM2} tray_N={TRAY_N:.3f}")
    t_start = time.time()
    for pad in pads:
        locate(D, pad)
        say("移動感測器，讓壓頭對準這一格的 X 中心，壓頭停在離表面大約一毫米。好了以後把手移開，我會等二十五秒再歸零。")
        time.sleep(25)
        off = zta_wait(D); rec.mark(D, f"{tag} offset {pad} {off:+.3f}")
        for k in range(1, reps + 1):
            for p in levels:
                F = p * A_MM2 / 1000 - TRAY_N; tol = max(TOL * F, 0.06)
                say(f"荷重設定 {F:.1f} 牛頓，按開始。")
                ok = 0; t0 = time.time(); on = False
                while time.time() - t0 < 240:
                    v = zta_now(D)
                    if v is not None and abs(abs(v - off) - F) <= tol:
                        ok += 1
                        if ok >= 3:
                            on = True; break
                    else:
                        ok = 0
                    time.sleep(0.3)
                if not on:
                    say("沒有偵測到設定的荷重，這一步跳過。"); rec.mark(D, f"{tag} skip {pad} rep{k} p={p}")
                else:
                    rec.mark(D, f"{tag} on {pad} rep{k} p={p} F={F:.3f}")
                    while True:
                        v = zta_now(D)
                        if v is not None and abs(v - off) < 0.5 * F:
                            break
                        time.sleep(0.2)
                    rec.mark(D, f"{tag} lift {pad} rep{k} p={p}")
                while True:
                    v = zta_now(D)
                    if v is not None and abs(v - off) < 0.05:
                        break
                    time.sleep(0.3)
                rec.mark(D, f"{tag} off {pad} rep{k} p={p}")
                time.sleep(REST_S)
        say(f"{pad_zh(pad)} 完成。")
    dt = (time.time() - t_start) / 60
    rec.mark(D, f"{tag} done minutes={dt:.1f}")
    say(f"試驗台實驗 {tag} 完成，一共 {dt:.0f} 分鐘。")


def run_stair(D, pads, levels, reps, tag, hold=15.0):
    """Staircase like the pneumatic sweeps: step up through all levels WITHOUT unloading,
    hold `hold` s at each, return to zero only after the last level. Manual stand control."""
    rec.mark(D, f"{tag} start stand-STAIRCASE pads={','.join(pads)} levels={levels} reps={reps} A={A_MM2} extra_N={TRAY_N:.3f} hold={hold}")
    t_start = time.time()
    for pad in pads:
        locate(D, pad)
        say("讓壓頭對準球頂，停在大約一毫米上方。好了以後把手移開，我會等二十五秒再歸零。")
        time.sleep(25)
        off = zta_wait(D); rec.mark(D, f"{tag} offset {pad} {off:+.3f}")
        for k in range(1, reps + 1):
            say("階梯加壓開始，中間不要退回。")
            for p in levels:
                F = p * A_MM2 / 1000 - TRAY_N; tol = max(TOL * F, 0.06)
                say(f"加到 {F:.1f} 牛頓。")
                ok = 0; t0 = time.time()
                while time.time() - t0 < 180:
                    v = zta_now(D)
                    if v is not None and abs(abs(v - off) - F) <= tol:
                        ok += 1
                        if ok >= 3:
                            break
                    else:
                        ok = 0
                    time.sleep(0.3)
                say("停。")
                rec.mark(D, f"{tag} on {pad} rep{k} p={p} F={F:.3f}")
                time.sleep(hold)
                rec.mark(D, f"{tag} end {pad} rep{k} p={p}")
            say("退回到零。")
            while True:
                v = zta_now(D)
                if v is not None and abs(v - off) < 0.05:
                    break
                time.sleep(0.3)
            rec.mark(D, f"{tag} off {pad} rep{k}")
            if k < reps:
                say("休息六十秒。"); time.sleep(60)
        say(f"{pad_zh(pad)} 完成。")
    dt = (time.time() - t_start) / 60
    rec.mark(D, f"{tag} done minutes={dt:.1f}")
    say(f"階梯實驗 {tag} 完成，一共 {dt:.0f} 分鐘。")


def run(D, pads, levels, reps, tag):
    rec.mark(D, f"{tag} start stand pads={','.join(pads)} levels={levels} reps={reps} A={A_MM2} tray_N={TRAY_N:.3f} hold={HOLD_S} rest={REST_S}")
    t_start = time.time()
    for pad in pads:
        locate(D, pad)
        say("移動感測器，讓壓頭對準這一格的 X 中心。"
            "然後把壓頭降到離表面大約一毫米，不要碰到。好了以後把手移開，我會等二十五秒再歸零。")
        time.sleep(25)
        off = zta_wait(D); rec.mark(D, f"{tag} offset {pad} {off:+.3f}")
        say("開始。")
        for k in range(1, reps + 1):
            for p in levels:
                F = p * A_MM2 / 1000 - TRAY_N
                tol = max(TOL * F, 0.06)
                say(f"加到 {F:.1f} 牛頓。")
                ok = 0; t0 = time.time()
                while time.time() - t0 < 180:
                    v = zta_now(D)
                    if v is not None and abs(abs(v - off) - F) <= tol:
                        ok += 1
                        if ok >= 3:
                            break
                    else:
                        ok = 0
                    time.sleep(0.3)
                if ok < 3:
                    say("等太久了，這一步跳過，請退回。"); rec.mark(D, f"{tag} skip {pad} rep{k} p={p}")
                else:
                    say("停。")
                    rec.mark(D, f"{tag} on {pad} rep{k} p={p} F={F:.3f}")
                    time.sleep(HOLD_S)
                    say("退回。")
                    rec.mark(D, f"{tag} lift {pad} rep{k} p={p}")
                t1 = time.time()
                while time.time() - t1 < 120:
                    v = zta_now(D)
                    if v is not None and abs(v - off) < 0.05:
                        break
                    time.sleep(0.3)
                rec.mark(D, f"{tag} off {pad} rep{k} p={p}")
                time.sleep(REST_S)
        say(f"{pad_zh(pad)} 完成。請把壓頭升高，拿起托盤。")
        time.sleep(10)
    dt = (time.time() - t_start) / 60
    rec.mark(D, f"{tag} done minutes={dt:.1f}")
    say(f"試驗台實驗 {tag} 完成，一共 {dt:.0f} 分鐘。")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("session")
    ap.add_argument("--pads", default="r2c2,r2c4,r3c2,r3c4")
    ap.add_argument("--levels", default="5,6,8,10.5,13.5,16.5,20")
    ap.add_argument("--reps", type=int, default=2); ap.add_argument("--tag", default="S1")
    ap.add_argument("--area", type=float, default=A_MM2); ap.add_argument("--tray-n", type=float, default=TRAY_N)
    ap.add_argument("--auto", action="store_true", help="EMX cycle mode 'load keep' does the loading")
    ap.add_argument("--stair", action="store_true", help="staircase without unloading (pneumatic-like history)")
    ap.add_argument("--rest", type=float, default=REST_S)
    A = ap.parse_args(); A_MM2, TRAY_N, REST_S = A.area, A.tray_n, A.rest
    (run_stair if A.stair else run_auto if A.auto else run)(Path(A.session), A.pads.split(","), [float(x) for x in A.levels.split(",")], A.reps, A.tag)
