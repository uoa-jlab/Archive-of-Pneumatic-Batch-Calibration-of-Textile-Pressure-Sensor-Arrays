# Experiment log, 2026-09-24 to 2026-09-26

Chronological record of the measurement session. Run labels match `data/raw/events.csv` and the
plateau tables in `data/processed/`. Times are JST.

Setup: one 5×7 embroidered array (perforated 0.8 mm spacer, cell pitch about 19.6 mm), read by
controller board AC14 (v1.5.F, firmware v1.5.0, later v1.5.1), in the Container_V5 chamber (inner
cavity 225 × 130 mm, depth below the lid 39.98 mm).

## Pressure scale

Until 2026-09-25 00:51 the MPXV5050GP gauge was supplied from the Arduino Vin pin (10.94 V instead of
5 V). Its output is ratiometric, so every reading taken before that time is too high by a factor of
about 2.19. The supply was moved to 5 V; the open-air output then read 0.235 V (within specification)
and the zero offset was 0.384 kPa. Evidence for the error: contact/chamber ratio of about 0.42 on the
force-gauge plate, a 20 mL syringe Boyle's-law check giving gauge reading = 1.94 to 2.02 × true + 0.7,
and the measured supply voltage.

| Period | Gauge pressure from the logged reading `kpa` |
|---|---|
| before t = 1790265092.8 (day 1) | p_g ≈ 0.457 × (kpa − 3.426), about ±3–5% |
| after (all data used in the paper) | p_g = kpa − 0.384 |

Day 1 results below are quoted on the old scale and marked as such. Their trends (number of preload
cycles needed, effect of the gap h, repeatability levels, presence of creep and hysteresis) do not
depend on the scale; their pressure values do.

## Day 1 (2026-09-24 02:00–09:20, old pressure scale)

### Infrastructure

- Recording: `code/lab_tools/rec.py` logs the 35-channel stream at about 60 Hz, the Arduino/force gauge
  state at 2 Hz and event markers. A 10 s watchdog restarts it after a dropped connection.
- Pressure control: `code/lab_tools/pcal.py` and `run_sweep.py`. While the compressor is on, only set
  points are sent; the stop command is sent only after the compressor is off and a residual-pressure
  test has passed. The runaway and hard-limit checks use only new readings taken with the valve closed.

### Incidents

1. Overpressure at 04:20. Sending PCTRL,0 with the compressor on made the Arduino firmware open the
   intake valve through a floating manual-switch input. The chamber exceeded 46.6 kPa (gauge saturated)
   for about 1 min. The firmware was changed so that PCTRL,0 always closes the intake valve and the
   manual-switch branch is disabled in pressure mode. The sensor zero returned to within ±21 mV.
2. The hard limit tripped twice on valve noise and on a repeated 1 Hz reading; the check was corrected.
3. Network switch power loss 05:04–05:18; no experimental data were lost.

### Results

| Topic | Result |
|---|---|
| Bench check | All 35 cells at the V_ref floor at zero load, no dead cells, adjacent crosstalk 2–5%. The on-board 10 kΩ pull-down on GPIO45 (column 6) leaks into the other cells of a read line; corrected in software, see `readout_characterization.md`. |
| Readout | Transimpedance topology confirmed. R_fb = 20 kΩ: linear, G_max 436 µS. 19 of 35 cells clipped at the top of the range, so R_fb was changed to 8.2 kΩ (quadratic model, G_max about 1110 µS). |
| Platform | Leak time constant about 4.6 s (not airtight), 0 to 40 kPa in about 4 s, ripple ±1 kPa at 40 kPa, level reached repeatably within 0.1–0.25 kPa. |
| Preload effect | Sensitivity at the top level rose from 0.87 to 1.00 over 10 cycles. Five cycles are not enough; after 7–8 cycles the change is within ±1.5% per cycle. |
| Gap h | h = 6.7 / 11.7 / 16.7 mm (nominal, see the correction below): the smaller the gap, the more uniform and the higher the response (within-array CV at 30 kPa: 0.36 / 0.49 / 0.71). Measured in the order 11.7, 6.7, 16.7, so drift does not explain it. h = 6.7 mm nominal was used afterwards. |
| Hysteresis | Descending branch above ascending; maximum 19% of full scale at 25 kPa, at most 2.4% at 5–8 kPa. Same at h = 11.7 and 6.7, so it is a material property. |
| Creep | 20 kPa held 5 min: G +8.7% (+5.3% in the first minute). Returns to zero immediately after unloading, no residual deformation. The hold time must therefore be fixed. |
| Calibration model | poly2(√G) fitted best on held-out points; see `model_selection.md`. |
| Repeatability, no reinstallation | Within a plateau 0.1–0.3%; between sweeps 5–12% (6–40 kPa). The first sweep after opening the lid read low; later sweeps agreed within ±4%. |

### Sensor observations

- Turn-on threshold about 2–3 kPa (expected for the spacer design); poor repeatability at 3–5 kPa.
- Abrupt shorts: r1c6 (about 7 kPa), r1c0 (about 11), r0c5 (about 28), r4c4 (about 33), all on the old
  scale. They appear as steps, not gradual changes. Row 1 is excluded entirely; the other two cells are
  excluded above their short pressure.
- Orientation: columns c run along the long side (c6 at the flexible-cable end), rows r along the short
  side (r0 on the controller side). The end columns c0 and c6 read about twice the middle columns
  independent of h.

### Additional measurements (09:30)

- Sensor thickness with calipers, no load, five edge points: 3.49 / 3.71 / 3.58 / 3.61 / 3.59 mm, i.e.
  3.60 ± 0.08 mm (previously assumed 3.3 mm). The gap values therefore become h = 6.38 mm for the
  20 + 10 mm blocks (written 6.7 above), 11.38 mm for 20 + 5 and 16.38 mm for 20 mm.
- Back-lit alignment photos did not work: the four layers, the black fabric and the spacer are opaque.
  Pad positions were measured from 600 dpi scans before ironing instead (`hardware/sensor/`).

## Day 2 (2026-09-24 20:50 to 09-25 04:10)

1. Force-gauge fixtures printed: mounting plate, PETG filler strips (installed long strip from the
   9.2 mm design, not measured; the spare from the 9.0 mm design measures 8.77 mm), weight trays d20/d25
   and TPU 90A soft discs.
2. Force gauge traceability: tray plus 200 / 500 / 1000 g weights agree within ±0.5%. After one impact
   the zero shifted by −0.35 N with unchanged gain. No sticking of the top plate in the mounting plate.
3. The gauge supply error was found and corrected (see Pressure scale). Syringe check after the fix:
   gain 0.91–0.96, within the uncertainty of the syringe method.
4. Platform acceptance on the corrected scale: 10 / 20 / 30 kPa reached; at 30 kPa the lid bows by
   about 1 mm; 35 kPa cannot be reached because the hot-glue seals leak, so the upper limit is about
   30 kPa (software limit 28 kPa). A 28 kPa hold over 5 min showed no drift.
5. Loading field on a 3×3 grid, see `loading_field.md`.
6. Sensor reinstalled with the 20 + 10 mm blocks (h = 6.38 mm). Trial sweep TR1 with R_fb = 8.2 kΩ: up
   to 20 kPa only the known shorts r0c5 and r4c4 clip; at 22.5–25 kPa r0c4 and r4c5 also clip and the
   highest other cell reads 3078 mV (limit about 3150 mV). The working range was set to 0–20 kPa.

## Day 3 (2026-09-25 18:10–20:22), installation 1

R_fb 8.2 kΩ, h = 6.38 mm. Sweep levels (gauge, kPa): 2, 2.5, 3, 4, 5, 6, 7, 8, 9, 10.5, 12, 13.5, 15,
16.5, 18, 19, 20; each level held 15 s, value = median of the last 10 s.

1. Repeated sweeps: L2Br1 (after 8 preload cycles; warm-up sweep), L2B2 (3 preload cycles, after an
   accidental switch to maintenance mode), L2B3b (2 preload cycles after a 6 min pause), L2B4, L2B5, and
   after a firmware update L2B6b (2 preload cycles). Field median of G:
   6 kPa 32.4 / 32.8 / 32.3 / 33.9 / 34.5 µS (CV 2.9%), then 35.1 in L2B6b;
   10.5 kPa 101 / 109 / 104 / 111 / 113 µS (CV 4.3%), then 118.7;
   20 kPa 419 / 424 / 422 / 429 / 425 µS (CV 0.9%), then 431.
   The relative distribution over the array stayed within ±3%. There is a slow rise of 1–3% per sweep,
   largest at mid pressure, with no step across the firmware update.
   Invalid: L2Br2 (maintenance mode), L2B3 (aborted before loading), L2B6 (network loss at 19:57,
   stopped at 10.5 kPa).
2. HYB: ascending and descending sweep at 3, 5, 8, 12, 16, 20 kPa.
3. Creep and recovery, `code/lab_tools/analyze_creep.py`: CRB10 and CRB20, 300 s hold and 300 s
   recovery. The values used in the paper (median over cells of G_i(t)/G_i(20 s)) are computed by
   `code/paper/make_figures.py`: +5.0% at 10 kPa and +3.7% at 20 kPa, residual after unloading within
   0.5%.
4. Firmware update of AC14 to v1.5.1 (on-device calibration disabled, raw output): zero at 0 kPa
   changed by 0–6 mV, frame rate about 60 Hz, no increase in noise.
5. At 19:57 the Raspberry Pi lost its network connection and was power-cycled. `pcal` was given
   network retries (up to 60 s).

## Day 4 (2026-09-25 22:50 to 09-26 06:43)

### Installation repeatability (L3)

Procedure per installation (`code/lab_tools/run_l3.sh`): remove the array, put it back at the same
nominal position, close the lid, 8 preload cycles at 20 kPa, warm-up sweep L3I<n>w, main sweep L3I<n>.
For installation 1 the warm-up and main sweeps are L2Br1 and L2B5.

- Installation 5 was discarded: the whole of column 6 came and went (near zero or doubled, normal again
  at 16.5 kPa), an intermittent flexible-cable or connector contact. It was repeated as installation 6
  (L3I6), where column 6 was normal.
- Valid installations: L2B2, L3I2, L3I3, L3I4, L3I6. Median per-cell CV of G:

| Pressure | Within installation 1 (L2B2–B5) | Across the 5 installations |
|---|---|---|
| 6–10.5 kPa | 5.6–6.3% | 10.3–11.4% |
| 13.5–16.5 kPa | 2.0–2.5% | 8.9–12.4% |
| 20 kPa | 1.8% | 5.5% |

  Reinstallation changes mainly the relative distribution over the cells. Field median at 20 kPa in
  installation order: 336 / 350 / 358 / 380 / 363 µS, no monotonic drift.
- The controller must be switched off before the flexible cable is unplugged (it hung once when the
  cable was plugged in with power on).

### Dead weights in the open chamber (exploratory)

The array stayed in installation 6 with the lid removed; reference curves L3I6w + L3I6. Tools:
`run_weights.py` (spoken prompts, automatic detection of placement and lift, photo 8 s after each
placement into `photos/weights/`) and `analyze_weights.py`. Trays d25 (491 mm²) and d20 (314 mm²); tray
and interface masses were weighed on the force gauge (events `WEIGH …`).

| Label | Interface | Content | Pressure from the pneumatic curve ÷ applied pressure |
|---|---|---|---|
| W1, W1b | – | void (script fault; pads not attached) | – |
| W2 | TPU 90A pad, 2 mm | r2c2, 5 levels, 2 rounds | 0.26–0.47, very sensitive to placement |
| W3 | 7 mL water bag | r2c2, d25, 3 levels × 2 | 0.91 when released at 20.56 kPa; 0.6–0.8 when held or off-centre |
| W4 | two layers of clear gel tape, tack reduced on a dusty balloon surface | r2c2, d25, 3 levels × 2 | 0.88 / 0.88 at 20 kPa, 0.95 / 0.86 at 10 kPa |
| W5, W5b | as W4; tray left in place, only the weight changed, 40 s rest after each unloading | r2c4, r3c2, r3c4, r2c2 × 500 / 1000 g × 3 rounds | see below |

W5/W5b, first round treated as warm-up (r2c2 includes W4):

| Cell | 10.33 kPa | 20.32 kPa | CV at one position |
|---|---|---|---|
| r2c2 | 0.77 | 0.81 | 7–11% (includes two re-placements of the tray) |
| r2c4 | 0.64 | 0.71 | 1–4% |
| r3c2 | 0.38 | 0.67 | <1% |
| r3c4 | 0.50 | 0.61 | 1% |

- 200 g (4.3 kPa) is near the turn-on threshold and gave almost no signal; not used.
- The result is dominated by the contact interface (hard pad 0.3–0.5, soft conforming interfaces
  0.6–0.9). Repeats at one position agree within 1%, but re-placing the tray changes the result by about
  ±25%. Even with a soft interface the ratio is 20–40% low, more so at low pressure, and differs between
  cells.
- The gel was slightly tacky and pulled on the surface when lifted.

Post-weights sweep PW1 (03:28–03:40): tray and gel removed, blocks put back without moving the sensor,
8 preload cycles, sweep. Field median at 20 kPa changed from 363 to 360 µS (−1%). Cells loaded with
weights dropped more: PW1/L3I6 at 16.5–20 kPa r2c4 0.71/0.89, r3c2 0.70/0.72, r3c4 0.68/0.83,
r2c2 1.00/1.04, other cells 0.95/0.99 (median), probably because the gel pulled on the surface. With PW1
as reference the weight ratios at 20.32 kPa become r2c2 0.81, r2c4 0.80, r3c2 0.79, r3c4 0.74. Range for
the gel interface: 0.61–0.81 at 20 kPa, 0.38–0.77 at 10 kPa.

### Cross-installation calibration (`code/lab_tools/cross_install_cal.py`)

Per-cell curve p = poly2(√G) fitted on 3–20 kPa and evaluated on 6–20 kPa against the measured chamber
pressure (kPa; median error = median of |error|). These are the single-split values; the paper reports
mean ± SD over all splits from `code/paper/make_figures.py`.

| Case | Median error | Median error % | RMSE | Bias |
|---|---|---|---|---|
| 0: one pooled curve, installation 1 → the other four | 1.22 | 10.4% | 2.16 | +0.05 |
| A: within installation 1 (L2B2/B3b/B4 → L2B5/B6b) | 0.40 | 3.1% | 0.65 | +0.12 |
| B: across installations (1 → 2, 3, 4, 6) | 0.53 | 4.6% | 0.90 | +0.19 |
| C: leave one installation out | 0.51 | 4.2% | 0.82 | −0.08 |
| D: B plus per-cell rescaling at 10.5 kPa | 0.60 | 5.3% | 20.6 | fails by extrapolation |

The per-cell CV of G across installations (about 10%) corresponds to about 5% in pressure, because G
grows roughly with p².

### Force stand outside the chamber (installation 7)

IMADA EMX-500N-FA stand with ZTA-500N gauge, 04:10–06:15. The array was removed from the chamber (with
the controller off) and placed on the stand. Tools: `zta_log.py` (25 Hz to `data/raw/zta.csv`),
`run_stand.py`, `run_hold.py`, `analyze_stand.py`, `analyze_ramp.py`, `analyze_hold.py`; dome puck from
`make_dome_puck.py` (R 11.4 mm, centre on the d25 contact face).

Trials, all on r2c2:
- S1: two screws protruded from the base; void.
- S2: gel plus release film; ratio 0.5–0.65, film too stiff.
- S3 and RAMP1: extension rod, TPU pad and one gel layer; ratio 0.2–0.5, no increase with force.
- RAMP2 to RAMP4 (tray with two gel layers on a 15% infill block, on a steel table with paper, with a
  dome puck for self-levelling): ratio about 0.2 below 16 kPa in all three.
- The cause was time. Under a continuous ramp the reading kept rising during the hold (478 to 756 mV in
  16 s). With pressure applied by air, G settles within 5–15 s (CRB10 101 µS, higher than the 85 µS of
  the stepped sweep), so the slow part is the gel flowing into the 8 mm holes, not the sensor.

Hold tests (2–3 min at the target; tray with two gel layers and dome puck; d25, 491 mm²; tray and puck
0.19 N). Ratio = pressure from that cell's pneumatic curve ÷ applied pressure, with the L3I6 curve and
the PW1 curve; W5 values from the chamber in brackets:

| Cell | 10 kPa | 20 kPa |
|---|---|---|
| r2c2 (HOLD1, 180 s) | – (W5 0.77) | 0.87 / 0.85 (W5 0.81) |
| r2c4 | 0.70 / 0.68 (0.64) | 0.80 / 0.92 (0.71) |
| r3c2 | 0.38 / 0.47 (0.38) | 0.90 / about 0.99, PW1 curve at its top (0.67) |
| r3c4 | 0.50 / 0.57 (0.50) | 0.67 / 0.82 (0.61) |

- At 20 kPa the ratio rises with time and levels off after 60–120 s (r2c2: 0.66 at 0 s, 0.83 at 60 s,
  0.87 at 120 s).
- The low readings at 10 kPa are almost the same in the chamber (installation 6) and on the stand
  (installation 7), for example 0.38 for r3c2 and 0.50 for r3c4. A solid interface does not press the
  fabric into the holes the way a fluid does, and the shortfall differs from cell to cell.

### Contact check and installation 8 (06:25–06:43)

- The contacts of the flexible cable had worn from repeated plugging; two new cables were fitted.
  `scan_contacts.py` checks every sweep for columns or rows that jump together, columns at zero and
  non-monotonic readings. Only installation 5 (already discarded) and column 6 of L3I6 at 7.0 kPa were
  affected; those four cells are masked in `code/paper/make_figures.py`. They were already removed by
  the G ≤ 0 filter, so the cross-installation result is unchanged.
- Installation 8 (L3I8, new cables, 20 + 10 mm blocks, 8 preload cycles, sweep): contacts normal. Field
  median at 20 kPa: 363 (L3I6), 360 (PW1), 352 (L3I8) µS. This is installation 6 in the paper.
- Cells used on the stand changed from PW1 to L3I8: r2c2 88 to 57 µS at 10.5 kPa and 369 to 297 µS at
  20 kPa (−20 to −35%); r2c4 −5 to −8%; r3c2 +10%; r3c4 −8 to −19%. Data of r2c2 after the stand tests
  are flagged.

## Day 5 (2026-09-26 19:08–19:34), same installation 12.5 h later

- L4r, no preload: field median 3–11% below L3I8 (10.5 kPa −9.3%, 15 kPa −10.9%, 20 kPa −8.4%).
- L4p, after 8 preload cycles: +10.9 / +4.5 / +1.3 / +5.6% relative to L3I8 at 6 / 10.5 / 15 / 20 kPa;
  per-cell CV of G (n = 2) 5.8–8.8%.
- Calibration from L3I8 applied to L4p: median error 0.52 kPa (4.85%), RMSE 1.06 kPa, bias +0.19 kPa.
  Applied to L4r: 5.42%, RMSE 1.20 kPa, bias −0.59 kPa. Each measurement should be preceded by
  preconditioning.
- Contact check normal. Compressor off, residual-pressure test passed.

## Other notes

- The controller draws about 160 mA on average (about −27% charge per hour on a 600 mAh cell).
- `rec.py` flushes every 60 frames, so on-line decisions cannot use windows shorter than 1 s; this is
  why W1 failed.
