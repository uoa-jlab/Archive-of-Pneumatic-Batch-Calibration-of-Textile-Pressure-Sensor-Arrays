#!/usr/bin/env python3
"""Session recorder for the pneumatic calibration experiments.

  rec.py start <session_dir>   run in foreground (launch in background); writes
                               stream.csv (35 ch @60 fps + battery), pressure.csv (2 Hz),
                               events.csv (marks), rec.log
  rec.py mark <session_dir> <label...>   append a timestamped event
  rec.py peek <session_dir> [sec]        print per-pad median of the last N s minus
                                         the session's first-10-s baseline (5x7 grid)
All timestamps are host epoch seconds (time.time()).
"""
from __future__ import annotations
import csv, json, os, sys, threading, time
from pathlib import Path

API = "https://<SERVER_HOST>/newhorizons"
UID = "80456B76AC14"
USER, PASS = "<REDACTED>", "<REDACTED>"  # server credentials removed
NCH = 35
BATTERY_WARN_PCT = 25.0


def start(d: Path):
    import requests, websocket
    sys.path.insert(0, str(Path(__file__).parent))
    import pcal
    d.mkdir(parents=True, exist_ok=True)
    (d / "rec.pid").write_text(str(os.getpid()))
    log = open(d / "rec.log", "a", buffering=1)
    def L(msg): log.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    stop = threading.Event()

    def pressure_loop():
        new = not (d / "pressure.csv").exists()
        with open(d / "pressure.csv", "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["t", "kpa", "target_kpa", "adc", "control", "hold", "valve", "safety",
                            "imada_value", "imada_unit"])
            while not stop.is_set():
                t = time.time()
                try:
                    r = pcal._req("GET", "/api/v1/readings/all")
                    u, im = r["uno"], r.get("imada") or {}
                    w.writerow([f"{t:.3f}", u["pressure_kpa"], u["target_kpa"], u["adc"],
                                int(u["control_enabled"]), int(u["hold_mode"]), int(u["valve_open"]),
                                int(bool(u.get("safety_latched"))), im.get("value", ""), im.get("unit", "")])
                    f.flush()
                except Exception as e:
                    L(f"pressure err {e}")
                time.sleep(max(0, 0.5 - (time.time() - t)))

    threading.Thread(target=pressure_loop, daemon=True).start()
    last_frame = [time.time()]

    def watchdog():
        # A blocking call (DNS/connect) can hang forever when the LAN drops;
        # exit instead and let the outer shell loop restart us.
        while True:
            time.sleep(5)
            if time.time() - last_frame[0] > 10:
                L("WATCHDOG: no frame for 10 s -> exit for restart")
                f.flush(); os._exit(3)

    threading.Thread(target=watchdog, daemon=True).start()
    new = not (d / "stream.csv").exists()
    f = open(d / "stream.csv", "a", newline="")
    w = csv.writer(f)
    if new:
        w.writerow(["t", "dev_ts", "frame_id", *[f"p{i}" for i in range(NCH)], "vbat_mv", "soc"])
    last_warn = 0.0
    while True:
        try:
            tok = requests.post(API + "/api/token", json={"username": USER, "password": PASS}, timeout=8).json()["token"]
            ws = websocket.create_connection(API.replace("https", "wss") + "/stream/ws",
                                             header=[f"Authorization: Bearer {tok}"], timeout=10)
            ws.recv()
            ws.send(json.dumps({"type": "subscribe", "device_uid": UID}))
            L("stream connected")
            n = 0
            while True:
                m = json.loads(ws.recv())
                # "snapshot" is the backend's cached last frame (can be hours old
                # when the device is off) -- record live "update" frames only.
                if m.get("type") != "update":
                    if m.get("type") in ("stream_ended", "error"):
                        L(f"stream msg {m}")
                    continue
                x = m["data"]; b = x.get("battery") or {}
                w.writerow([f"{time.time():.3f}", x.get("ts"), x.get("frame_id"), *x["p"],
                            b.get("vbat_mv", ""), b.get("soc_percent", "")])
                n += 1
                last_frame[0] = time.time()
                if n % 60 == 0:
                    f.flush()
                    soc = b.get("soc_percent")
                    if soc is not None and soc < BATTERY_WARN_PCT and time.time() - last_warn > 300:
                        L(f"BATTERY LOW {soc:.1f}% {b.get('vbat_mv')} mV"); last_warn = time.time()
        except Exception as e:
            L(f"stream err {e!r}; reconnect in 2 s")
            time.sleep(2)


def mark(d: Path, label: str):
    new = not (d / "events.csv").exists()
    with open(d / "events.csv", "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["t", "label"])
        w.writerow([f"{time.time():.3f}", label])
    print(time.strftime("%H:%M:%S"), "mark:", label)


def load_stream(d: Path, t_from=None, t_to=None):
    import numpy as np
    rows = []
    with open(d / "stream.csv") as f:
        r = csv.reader(f); next(r)
        for row in r:
            if len(row) < 3 + NCH:
                continue
            t = float(row[0])
            if (t_from is None or t >= t_from) and (t_to is None or t <= t_to):
                rows.append([t] + [float(v) for v in row[3:3 + NCH]])
    return np.array(rows)


def peek(d: Path, sec: float):
    import numpy as np
    a = load_stream(d)
    base = np.median(a[a[:, 0] < a[0, 0] + 10, 1:], axis=0)
    last = np.median(a[a[:, 0] > a[-1, 0] - sec, 1:], axis=0)
    diff = last - base
    print(f"frames={len(a)}  span={a[-1,0]-a[0,0]:.0f}s  age_of_last={time.time()-a[-1,0]:.1f}s")
    for r in range(5):
        print(" ".join(f"{diff[r*7+c]:7.0f}" for c in range(7)))


if __name__ == "__main__":
    cmd, d = sys.argv[1], Path(sys.argv[2])
    if cmd == "start":
        start(d)
    elif cmd == "mark":
        mark(d, " ".join(sys.argv[3:]))
    elif cmd == "peek":
        peek(d, float(sys.argv[3]) if len(sys.argv) > 3 else 2)
