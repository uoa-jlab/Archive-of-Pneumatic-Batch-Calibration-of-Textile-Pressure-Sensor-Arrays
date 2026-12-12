"""Safe pressure control, mirroring New-Horizons-Desktop PressureControlPlugin.tsx.

Constants and shutdown sequence are copied from the plugin. Compressor on/off is
always a human step: callers must get the operator's confirmation before
`start()` (compressor ON) and before `residual_test()` (compressor OFF).
"""
from __future__ import annotations
import json, os, sys, time, urllib.error, urllib.request

BASE = os.environ.get("PCAL_BASE", "http://<LAB_PI_HOST>:8000")   # lab Raspberry Pi pressure API
TOKEN = os.environ.get("PCAL_TOKEN", "")   # lab Pi API token (not published)

PRESSURE_MAX_KPA = 28.5   # reading; = ~28 kPa gauge. Chamber leak/hot-glue seals limit ~30 kPa (2026-09-25)
PRESSURE_BASELINE_KPA = 0.5   # was 3.5 = the old zero; see ZERO_READING_KPA
PRESSURE_RESIDUAL_TEST_KPA = 10
PRESSURE_RESIDUAL_TEST_TIMEOUT_S = 15
STABLE_TOLERANCE_KPA = 0.5
STABLE_CONFIRM_SAMPLES = 5
POLL_S = 0.5


API_RETRY_S = 60   # ride out a Pi/Wi-Fi hiccup (2026-09-25 19:57 the Pi dropped off the LAN mid-sweep)


def _req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}
    if data is not None:
        h["Content-Type"] = "application/json"
    t0 = time.time()
    while True:
        r = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(r, timeout=5) as resp:
                return json.loads(resp.read())
        except (OSError, TimeoutError) as e:   # URLError is an OSError; HTTPError too, so let those through
            if isinstance(e, urllib.error.HTTPError) or time.time() - t0 > API_RETRY_S:
                raise
            print(f"{time.strftime('%H:%M:%S')} WARN pressure API unreachable ({e}); retrying", file=sys.stderr, flush=True)
            time.sleep(2)


def uno():
    return _req("GET", "/api/v1/readings/all")["uno"]


def set_target(kpa: float):
    kpa = float(kpa)
    if not (0 <= kpa <= PRESSURE_MAX_KPA):
        raise ValueError(f"target {kpa} outside 0..{PRESSURE_MAX_KPA} kPa")
    return _req("POST", "/api/v1/pressure/target", {"target_kpa": kpa})


def stop():
    return _req("POST", "/api/v1/pressure/stop")


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


ZERO_READING_KPA = 0.384        # MPX reading at atmosphere after the Vs fix (2026-09-25 00:52).
# Before 00:51 on 2026-09-25 the MPXV5050GP was powered from Vin = 10.94 V instead of 5 V, so every
# reading was ratiometrically inflated x2.19 (zero 3.426). True gauge (old data) ~= 0.457*(reading-3.426).
OVERSHOOT_ABORT_KPA = 2.0       # DeviceSettingsPage: valve open and > target+2, 3 samples
OVERSHOOT_ABORT_SAMPLES = 3
HARD_CEILING_KPA = 46.0         # valve-closed reading above this, 2 in a row -> stop
ABS_CEILING_KPA = 49.0          # any reading above this, 3 in a row -> stop (ignores the valve flag)
# The intake solenoid couples noise onto A0 while energized (see the UNO sketch):
# single valve-open samples can read ~47-50 kPa at ~40 kPa real. Never trip on one.
_overshoot = 0
_ceil = 0
_abs = 0
_last_k = None


class Runaway(Exception):
    pass


def safety_check(u, target):
    """Stop control and raise on runaway / hard ceiling. Call on every poll."""
    global _overshoot, _ceil, _abs, _last_k
    k = u["pressure_kpa"]
    # The UNO reports ~1 Hz and we poll at 2 Hz: an unchanged value is the same
    # sample read twice, so only a *new* value may advance the ceiling counters.
    fresh = k != _last_k or k >= 49.9     # a pegged (saturated) sensor repeats 50.0 forever
    _last_k = k
    if fresh:
        _ceil = _ceil + 1 if (k > HARD_CEILING_KPA and not u["valve_open"]) else 0
        _abs = _abs + 1 if k > ABS_CEILING_KPA else 0
    if _ceil >= 2 or _abs >= 3:
        stop(); raise Runaway(f"hard ceiling: {k} kPa (valve_open={u['valve_open']})")
    if u["valve_open"] and k > target + OVERSHOOT_ABORT_KPA:
        _overshoot += 1
        if _overshoot >= OVERSHOOT_ABORT_SAMPLES:
            stop(); raise Runaway(f"runaway: target {target} current {k}")
    else:
        _overshoot = 0


def gauge(u):
    return u["pressure_kpa"] - ZERO_READING_KPA


def wait_stable(target, timeout=90):
    """Plugin rule: |kPa-target|<=0.5 for 5 consecutive 0.5 s polls."""
    n = 0; t0 = time.time(); u = None
    while time.time() - t0 < timeout:
        try:
            u = uno()
            safety_check(u, target)
            if abs(u["pressure_kpa"] - target) <= STABLE_TOLERANCE_KPA:
                n += 1
                if n >= STABLE_CONFIRM_SAMPLES:
                    return True, u
            else:
                n = 0
        except Runaway:
            raise
        except Exception as e:  # transient
            log(f"poll error {e}")
        time.sleep(POLL_S)
    return False, u


def begin_stop():
    """handleStop(): hold at baseline, then the operator turns the compressor OFF."""
    set_target(PRESSURE_BASELINE_KPA)
    log("target -> 3.5 kPa baseline. Ask the operator to turn compressor OFF.")


def residual_test():
    """runResidualSafetyTest(): call only after the operator confirmed compressor OFF."""
    set_target(PRESSURE_RESIDUAL_TEST_KPA)
    reached, u = wait_stable(PRESSURE_RESIDUAL_TEST_KPA, PRESSURE_RESIDUAL_TEST_TIMEOUT_S)
    if reached:
        set_target(PRESSURE_BASELINE_KPA)
        log(f"RESIDUAL UNSAFE: still reached 10 kPa ({u}). Held at baseline; retry later.")
        return False
    stop()
    log(f"residual depleted (last {u and u['pressure_kpa']} kPa) -> control stopped. SAFE.")
    return True


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        print(uno())
    elif cmd == "begin_stop":
        begin_stop()
    elif cmd == "residual_test":
        residual_test(); print(uno())
    elif cmd == "set":
        set_target(float(sys.argv[2])); ok, u = wait_stable(float(sys.argv[2]))
        log(f"stable={ok} {u}")
