#!/usr/bin/env python3
"""Voice-guided dead-weight test (plan 08 step 2 / 09): sensor stays in the chamber, lid off.

  run_weights.py <session> weigh                 tare trays (+ TPU pad) on the IMADA probe
  run_weights.py <session> run --pads r2c2,r3c4 [--reps 3] [--tag W1]

No pneumatics here (compressor OFF, control stopped). Prompts are spoken with macOS `say`
(Meijia, zh_TW) and printed. Each step: prompt "place" -> wait until the target pad rises
> ON_MV above its zero -> hold HOLD_S -> prompt "lift" -> wait until it is back under
OFF_MV -> REST_S unloaded. Marks (events.csv):
  "<tag> on <pad> <tray> <mass_g> rep<k>" / "<tag> off ..."    (t_on = detected contact)
Plateau for analysis = median of [t_on+WIN0, t_on+WIN1] -- matches the pneumatic sweeps,
whose window is ~5-15 s after the chamber reached target.
Per step it also prints the pad's rise and the largest neighbour (centering check).
"""
import argparse, json, subprocess, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import pcal, rec

ON_MV, OFF_MV = 20.0, 12.0
HOLD_S, REST_S, WIN0, WIN1 = 20.0, 20.0, 5.0, 15.0
PLACE_TIMEOUT_S = 180
# ascending pressure; tray d25 = 491 mm^2, d20 = 314 mm^2
STEPS = [("d25", 200), ("d20", 200), ("d25", 500), ("d20", 500), ("d25", 1000)]
TRAY_ZH = {"d25": "大托盤", "d20": "小托盤"}


def say(msg):
    print(time.strftime("%H:%M:%S"), "SAY:", msg, flush=True)
    subprocess.run(["say", "-v", "Meijia", msg])


def tail(D, sec, nbytes=600_000):
    with open(D / "stream.csv", "rb") as f:
        f.seek(0, 2); size = f.tell(); f.seek(max(0, size - nbytes))
        lines = f.read().decode(errors="ignore").splitlines()[1:]
    t_min = time.time() - sec; rows = []
    for ln in lines:
        x = ln.split(",")
        if len(x) >= 38 and x[0][:1].isdigit() and float(x[0]) >= t_min:
            rows.append([float(v) for v in x[3:38]])
    return np.array(rows)


def now(D, sec=1.2):
    """median of the most recent ~sec of frames; waits until at least one frame is there."""
    while True:
        a = tail(D, sec)
        if len(a):
            return np.median(a, 0)
        time.sleep(0.2)


def pad_idx(s):
    return int(s[1]) * 7 + int(s[3])


def pad_zh(s):
    return f"R {s[1]}，C {s[3]}"


def imada():
    return pcal._req("GET", "/api/v1/readings/all")["imada"]["value"]


def imada_stable(n=6, tol=0.02, timeout=60):
    buf = []; t0 = time.time()
    while time.time() - t0 < timeout:
        buf = (buf + [imada()])[-n:]
        if len(buf) == n and max(buf) - min(buf) <= tol:
            return float(np.median(buf))
        time.sleep(0.5)
    return float(np.median(buf))


def weigh(D, trays=("d25", "d20"), what="它的軟墊", out_name="weights_tray_mass.json"):
    out = {}
    say("秤重。IMADA 上面先清空。")
    z = imada_stable(); print(f"  zero {z:+.2f} N")
    for tray in trays:
        say(f"請把{TRAY_ZH[tray]}和{what}一起放到 IMADA 上。")
        t0 = time.time()
        while abs(imada() - z) < 0.05:          # wait as long as it takes; re-prompt every 90 s
            if time.time() - t0 > 90:
                say(f"還在等{TRAY_ZH[tray]}。"); t0 = time.time()
            time.sleep(0.5)
        time.sleep(3); v = imada_stable()
        out[tray] = {"N": round(v - z, 3), "g": round((v - z) / 9.80665 * 1000, 1)}
        say(f"{TRAY_ZH[tray]}加{what}，{out[tray]['g']:.0f} 克。請拿下來。")
        while abs(imada() - z) > 0.05:
            time.sleep(0.5)
    (D / "analysis" / out_name).write_text(json.dumps(out, indent=1))
    rec.mark(D, f"WEIGH {out_name} {json.dumps(out)}")
    print(out)


def run(D, pads, reps, tag, steps=STEPS, mass_file="weights_tray_mass.json", keep_tray=False):
    tm = json.loads((D / "analysis" / mass_file).read_text())
    rec.mark(D, f"{tag} start keep_tray={keep_tray} pads={','.join(pads)} reps={reps} steps={steps} mass_file={mass_file} hold={HOLD_S} rest={REST_S}")
    t_start = time.time(); n_int = 0
    for pad in pads:
        i = pad_idx(pad)
        say(f"下一格是 {pad_zh(pad)}。請用手指輕按一下那一格的位置。")
        while True:                                   # finger locator
            z = np.median(tail(D, 2), 0)
            t0 = time.time(); hit = None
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
        while (now(D) - z).max() > 15:   # finger off before the first zero
            time.sleep(0.2)
        if keep_tray:
            say("請把大托盤對準這一格放好，托盤一直留著，之後只放砝碼、只拿砝碼。放好後把手移開。")
            time.sleep(15)
        else:
            say("記住這個位置，準備開始。")
            time.sleep(5)
        for k in range(1, reps + 1):
            for tray, m in steps:
                mass = m + tm[tray]["g"]; area = 491.0 if tray == "d25" else 314.2
                p = mass / 1000 * 9.80665 / area * 1000
                z = np.median(tail(D, 3), 0)
                say(f"{m} 克，輕輕放進托盤。" if keep_tray else f"{TRAY_ZH[tray]}，{m} 克。放上。")
                n_int += 1; t0 = time.time(); t_on = None
                while time.time() - t0 < PLACE_TIMEOUT_S:
                    if now(D)[i] - z[i] > ON_MV:
                        t_on = time.time(); break
                    time.sleep(0.1)
                if t_on is None:
                    say("等太久了，這一步跳過。"); rec.mark(D, f"{tag} skip {pad} {tray} {m} rep{k}"); continue
                label = f"{pad} {tray} {m} rep{k} p={p:.2f}"
                rec.mark(D, f"{tag} on {label}")
                time.sleep(WIN1)
                a = tail(D, WIN1 - WIN0)
                d = np.median(a, 0) - z
                nb = d.copy(); nb[i] = -1e9; nb[7:14] = -1e9; j = int(nb.argmax())
                warn = "  <-- neighbour high: off-centre?" if d[j] > 0.25 * d[i] else ""
                print(f"    {label}: target +{d[i]:.0f} mV, max neighbour r{j // 7}c{j % 7} +{d[j]:.0f}{warn}", flush=True)
                time.sleep(max(0, HOLD_S - WIN1))
                say("拿起砝碼。" if keep_tray else "拿起。")
                rec.mark(D, f"{tag} lift {label}")
                t1 = time.time()
                while time.time() - t1 < 60 and now(D)[i] - z[i] > OFF_MV:
                    time.sleep(0.2)
                rec.mark(D, f"{tag} off {label}")
                if d[j] > 0.25 * d[i]:
                    say("旁邊那一格也有反應，下一次放的時候請對準中心。")
                time.sleep(REST_S)
        say(f"{pad_zh(pad)} 完成。" + ("請把托盤拿起來。" if keep_tray else ""))
    dt = (time.time() - t_start) / 60
    rec.mark(D, f"{tag} done minutes={dt:.1f} placements={n_int}")
    say(f"砝碼實驗 {tag} 全部完成，一共 {dt:.0f} 分鐘。")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("session"); ap.add_argument("cmd")
    ap.add_argument("--pads", default="r2c2,r2c4,r3c2,r3c4"); ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--tag", default="W1")
    ap.add_argument("--steps", default="", help="e.g. d25:200,d25:500,d25:1000 (default: all 5)")
    ap.add_argument("--trays", default="d25,d20"); ap.add_argument("--what", default="它的軟墊")
    ap.add_argument("--mass-file", default="weights_tray_mass.json")
    ap.add_argument("--rest", type=float, default=REST_S)
    ap.add_argument("--keep-tray", action="store_true", help="tray stays on the pad; only the weight is placed/lifted")
    A = ap.parse_args(); D = Path(A.session)
    steps = [(x.split(":")[0], int(x.split(":")[1])) for x in A.steps.split(",")] if A.steps else STEPS
    if A.cmd == "weigh":
        weigh(D, A.trays.split(","), A.what, A.mass_file)
    else:
        REST_S = A.rest
        run(D, A.pads.split(","), A.reps, A.tag, steps, A.mass_file, A.keep_tray)
