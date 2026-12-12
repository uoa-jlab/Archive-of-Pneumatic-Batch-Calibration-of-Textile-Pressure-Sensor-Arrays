# First inflation (S1, S2), 2026-09-24

Gap h = 11.7 mm nominal (20 + 5 mm blocks; 11.38 mm after the thickness correction), R_fb = 20 kΩ.
All pressures on this page are on the old scale (gauge supplied at 10.94 V); gauge pressure here means
reading − 3.426 kPa. To convert to the corrected scale use p_g ≈ 0.457 × (reading − 3.426), see
`experiment_log.md`.

## Overpressure in run 1 (04:19–04:21)

Sending PCTRL,0 with the compressor on opened intake valve 5 through a floating manual-switch input.
The chamber exceeded 46.6 kPa (gauge saturated) for about 1 min and all 35 cells clipped. The compressor
was switched off and the hose pulled. The Arduino firmware was corrected afterwards. The sensor zero
returned to within ±21 mV 20 s after venting.

## Platform (run 2, after the firmware fix)

- 0 to 40 kPa in about 4 s (about 10 kPa/s); controller status reported at about 1 Hz.
- Passive leak with the intake valve closed: 9.83 to 3.31 kPa in 4 s, then a plateau near 0.3 kPa;
  time constant about 4.6 s near 10 kPa. 40 to 0.5 kPa in about 24 s.
- Ripple at 40 kPa about ±1 kPa (pulsed refilling).
- Residual-pressure test: after the compressor is switched off, the remaining air can still push the
  reading to 8.4 (about 5 kPa gauge); it does not reach 10 within 15 s, which is the safety criterion.

## Sensor response (R_fb = 20 kΩ)

- At 5 kPa the read lines differ strongly (r1 about 200 mV, r4 about 10 mV); the seven cells of one read
  line are similar.
- Clipped cells: 1–2 at 10 kPa, 2 at 20 kPa, 2–3 at 25 kPa, 8 at 30 kPa, 19 of 35 at 40 kPa. r1c0 and
  r1c6 clip already at 8–11 kPa.
- Extrapolated maximum G at 40 kPa about 830 µS (r0c0, r0c6). R_fb was therefore changed to 8.2 kΩ
  (G_max about 1063 µS, 28% margin).

## Preload effect (run 2, part C: 10 cycles to 40 kPa)

The time since the overpressure was counted as rest. Thirteen cells never clipped; G over the last 8 s
of each 40 kPa hold:

| Cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| G/G10 | 0.873 | 0.915 | 0.919 | 0.946 | 0.939 | 0.961 | 0.984 | 0.976 | 0.985 | 1.000 |
| Zero drift (mV) | 8.9 | 18.0 | 21.0 | 24.5 | 24.6 | 26.0 | 25.7 | 28.0 | 29.4 | 29.9 |

Five cycles are not enough (0.94); after about seven cycles the change is within ±1.5% per cycle. Every
later installation was therefore preconditioned with eight cycles. Part of the zero drift comes from
unloading only to 0.5 kPa before the next cycle.

## Orientation (06:11, finger press with camera)

Seen from the camera with the flexible cable at the top: the select lines c (D1 to D13) run along the
long side of the chamber, c6 at the cable end and c0 at the far end; the read lines r (A2, A3, A9, A12,
A13) run along the short side, r0 on the left (controller side) and r4 on the right (lid side).

## Hysteresis (HY6.7, h = 6.7 mm nominal, 08:05–08:15)

(descending − ascending) / G_max: 5 kPa 1.5%, 8 kPa 2.4%, 12 kPa 8.6%, 16 kPa 9.9%, 20 kPa 14.1%,
25 kPa 19.1%, 30 kPa 14.4%, 35 kPa 8.4% of full scale. Same order as at h = 11.7 mm, so it is a
material property and not an effect of the gap.

## Creep (CR6.7b, 20 kPa for 5 min then 5 min recovery, 08:25–08:36)

CR6.7 is void (113 s missing because the recording computer went to sleep). Chamber pressure
19.94 ± 0.49 kPa. G rose by 8.7% (IQR 6.0–12.8%), 5.3% of it in the first minute. After unloading the
readings returned to zero at once (−1 µS after 5 min, a zero offset), with no residual deformation. The
hold time in calibration and use must therefore be the same (15 s, last 10 s used).
