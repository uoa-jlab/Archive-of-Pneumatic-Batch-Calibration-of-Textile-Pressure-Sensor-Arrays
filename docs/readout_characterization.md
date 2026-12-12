# Readout characterization, 2026-09-24

Controller AC14 (v1.5.F, firmware v1.5.0). Data in `data/raw/stream.csv`, fits in
`data/processed/r01*_fit.json`. Reference resistors were connected with a probe cable and clips; digital
filtering and on-device calibration were off, so each channel is the `analogReadMilliVolts` value.
Resistances were measured with a Fluke 101 (resistance accuracy about ±(0.9% + 2 digits)).

## R_fb = 20 kΩ (used only for the first inflation on day 1)

ADC1 03:44:55–03:51:10, ADC2 03:54:35–04:01:30. Linear fit V = a + b·G:

| Channel | a (mV) | b (mV/µS) | R² | Open (mV) | Clip (mV) | G_max (µS) |
|---|---|---|---|---|---|---|
| ch0 = A2/GPIO3 (ADC1), select D1/GPIO18 | 312.0 | 6.532 | 0.999995 | 310.1 | 3159 | 436 |
| ch21 = A12/GPIO13 (ADC2), select D1/GPIO18 | 334.3 | 6.498 | 0.999980 | 331.5 | 4990 (see note) | about 436 |

Note: when ADC2 saturates, `analogReadMilliVolts` extrapolates the raw value to 4990 mV. ADC2 readings
above about 3100 mV are treated as clipped.

- The readout is a transimpedance stage: V is linear in G and the open-circuit value equals V_ref
  (0.31–0.33 V).
- From 3 to 213 µS (4.7 kΩ to 100 kΩ) the back-calculated G is within 0.7% (ADC1) and 1.9% (ADC2).
  Above 200 kΩ a 1–2 mV non-linearity gives 5–8% error.
- The two ADCs differ by 0.5% in slope and about 22 mV in offset; each cell's own zero-load value is
  subtracted.
- Noise: single-frame SD 1.0–1.4 mV, i.e. 0.15–0.2 µS.
- ADC2 with Wi-Fi active: one or two spikes of up to 14 mV every 10 s, removed by the median.
- Temperature drift over the test: 608.1 to 608.4 mV on the 22 kΩ resistor (+0.05%).
- With the sensor connected and unloaded, ch0 reads 323 mV against 310 mV open, i.e. about 2 µS
  (about 500 kΩ) residual conductance per cell.

## Column-6 leak through the GPIO45 pull-down

GPIO45 (D13, column 6) has an on-board 10 kΩ pull-down (R11). When a column-6 cell conducts, the other
cells of the same read line see an extra conductance 1/(R_c6 + R11). Measured with A12–D1 fixed at 22 kΩ
(04:09–04:11):

| A12–D13 | ch27 (c6) | ch21 (c0) change | ΔG | R11 = 1/ΔG − R_c6 |
|---|---|---|---|---|
| 10.031 kΩ | 978 mV (99.1 µS) | +322 mV | 49.6 µS | 10.13 kΩ |
| 4.7069 kΩ | 1730 mV (214.8 µS) | +440 mV | 67.7 µS | 10.06 kΩ |
| short | clipped | +656 mV | 101.0 µS | 9.91 kΩ |

Correction used in the analysis: G_meas(r, c ≠ 6) = G(r, c) + 1/(R(r, c6) + 10.0 kΩ), with R(r, c6)
taken from the column-6 reading of the same frame. When the column-6 cell clips (R < 2.3 kΩ) the leak
can only be bounded to 81–100 µS.

## R_fb = 8.2 kΩ (all data in the paper)

R_fb was changed to 8.2 kΩ ±1% at about 05:00 because many cells clipped at the highest pressures.
Measured values: 8.20, 8.19, 8.19, 8.20, 8.18 kΩ on the five read lines.

Retest 05:21–05:37. Above about 2.5 V the ADC compresses, so a quadratic model is used:
V = V0 + c1·G + c2·G² (G in µS, V0 = each cell's own zero).

| Channel | V0 open (mV) | c1 (mV/µS) | c2 (mV/µS²) | Max residual | G error (4.7 kΩ to 1 kΩ) | Clip, G_max |
|---|---|---|---|---|---|---|
| ch0 A2 (ADC1) | 310.0 | 2.6657 | −9.45e-5 | 4.2 mV | ≤ 0.1% | 3159 mV, 1113 µS |
| ch21 A12 (ADC2) | 330.5 | 2.6606 | −8.87e-5 | 5.1 mV | ≤ 0.5% | above 3100 mV, about 1080 µS |

- c1 differs by 0.19% between the two ADCs, the same order as the R_fb tolerance.
- 1 kΩ (999 µS) does not clip: ADC1 2878 mV, ADC2 2899 mV.
- 10 kΩ and 22 kΩ: +1–2% error. At 56 kΩ and above (below 18 µS) the 1 mV quantization (about 0.38 µS)
  gives 5–30% error; averaging over the hold reduces it.
- No drift between the start and end of the test.
- The R11 leak (10.0 kΩ) does not depend on R_fb.
- Fit files: `r01b_adc1_fit.json`, `r01b_adc2_fit.json`.
