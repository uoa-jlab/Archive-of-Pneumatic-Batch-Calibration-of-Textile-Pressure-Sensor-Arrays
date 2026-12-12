#!/usr/bin/env python3
"""Log an IMADA ZT-series force gauge (e.g. the test stand's ZTA-500N) on the Mac.

  zta_log.py <session_dir> [port]     port default: first /dev/cu.usbmodem* / cu.usbserial*

Same protocol as the Pi's pressure_calibration_link driver: 115200 baud, send "D\\r",
reply like "-00.02NTO" (value, unit, status). Polls as fast as the gauge answers
(~10-20 Hz) and appends <session>/zta.csv: t (host epoch), value, unit, raw.
Compression reads positive or negative depending on the gauge setting -- analysis
takes the sign from the data.
"""
import csv, glob, re, sys, time
from pathlib import Path
import serial

PAT = re.compile(r"^(?P<v>[+-]\d+(?:\.\d+)?)(?P<u>[A-Za-z])(?P<s>[A-Za-z]*)$")
D = Path(sys.argv[1])
port = sys.argv[2] if len(sys.argv) > 2 else (sorted(glob.glob("/dev/cu.usbmodem*")) + sorted(glob.glob("/dev/cu.usbserial*")))[0]
new = not (D / "zta.csv").exists()
f = open(D / "zta.csv", "a", newline=""); w = csv.writer(f)
if new:
    w.writerow(["t", "value", "unit", "raw"])
print(time.strftime("%H:%M:%S"), "ZTA on", port, flush=True)
while True:
    try:
        s = serial.Serial(port, 115200, timeout=0.5, write_timeout=0.5)
        n = 0
        while True:
            s.reset_input_buffer(); s.write(b"D\r"); s.flush()
            raw = s.read_until(b"\r").decode("ascii", errors="ignore").strip()
            m = PAT.match(raw)
            time.sleep(max(0, 0.04 - (time.time() % 0.04)))   # ~25 Hz is plenty; the gauge answers >1 kHz
            if m:
                w.writerow([f"{time.time():.3f}", m["v"], m["u"], raw]); n += 1
                if n % 10 == 0:
                    f.flush()
                if n % 1500 == 1:
                    print(time.strftime("%H:%M:%S"), "ZTA", raw, flush=True)
    except Exception as e:
        print(time.strftime("%H:%M:%S"), "ZTA error", repr(e), "-> retry in 2 s", flush=True)
        time.sleep(2)
