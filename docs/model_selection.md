# Calibration model selection (L2r sweeps, day 1)

Sweeps L2r2–L2r5, h = 6.7 mm nominal, R_fb = 8.2 kΩ. Pressures are on the old scale (see
`experiment_log.md`); the comparison between models does not depend on the scale.

Training: calibration levels of L2r2 and L2r3 (7–40 kPa, 9 levels). Test: the held-out levels of L2r4
and L2r5 (6–38 kPa, 9 levels), so neither the test levels nor the test sweeps were used in fitting.
Reference = mean measured chamber pressure of each plateau. 28 cells (row 1 excluded; shorted cells set
to NaN above their short).

| Model | Held-out RMSE | Median error | Cell-to-cell CV after calibration |
|---|---|---|---|
| Piecewise-linear lookup | 1.92 kPa | 1.08 kPa (6.5%) | 9.0% |
| Power law G = a·p^b | 2.86 kPa | 1.27 kPa (8.4%) | 10.1% |
| poly2(√G) | 1.83 kPa | 0.91 kPa (5.3%) | 8.4% |
| poly3(log G) | 1.80 kPa | 0.85 kPa (5.3%) | 10.6% |

Cell-to-cell CV of the raw G: 44.5%. poly2(√G) was chosen (lowest median error, lowest CV, three
parameters).

## poly2(√G) by level

| Test level (kPa) | Measured | CV of raw G | CV after calibration | Median error | Cells |
|---|---|---|---|---|---|
| 6 | 6.05 | 55% | 13.2% | 28.8% | 28 |
| 8 | 7.94 | 47% | 11.2% | 12.0% | 28 |
| 10.5 | 10.60 | 45% | 7.3% | 4.2% | 28 |
| 13.5 | 13.35 | 38% | 6.0% | 3.5% | 28 |
| 17 | 16.78 | 35% | 7.1% | 4.3% | 28 |
| 21.5 | 21.26 | 38% | 11.7% | 6.8% | 28 |
| 27 | 27.14 | 51% | 9.4% | 3.7% | 26 |
| 33 | 32.65 | 47% | 5.6% | 5.1% | 26 |
| 38 | 37.46 | 45% | 3.7% | 2.3% | 26 |

The errors at 6 and 8 kPa are large because these levels lie below the lowest calibration level
(7 kPa) and are extrapolated.
