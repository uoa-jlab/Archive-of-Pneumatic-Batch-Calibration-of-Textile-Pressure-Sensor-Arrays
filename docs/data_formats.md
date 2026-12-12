# Data formats

All `t` columns are Unix epoch seconds. Local time in the documents is JST (UTC+9).

## data/raw

`stream.csv` (rebuild with `code/unpack_stream.sh`)
: Columns `t, dev_ts, frame_id, p0 … p34, vbat_mv, soc`. `p<i>` is the ADC reading in mV of cell
  `r{i // 7}c{i % 7}`; rows r0–r4 are the read lines and columns c0–c6 the select lines (Fig. 2b of the
  paper). About 60 Hz.

  Conductance: G = (−c1 + √(c1² + 4·c2·ΔV)) / (2·c2), with ΔV = V − V0. V0 is the zero-load value of the
  cell, taken from the `zero before sweep` window; c1 and c2 come from
  `data/processed/r01b_adc1_fit.json` (channels 0–20) and `r01b_adc2_fit.json` (channels 21–34). The
  column-6 leak correction is described in `docs/readout_characterization.md`. ADC saturation is about
  3150 mV (ADC1) and 3100 mV (ADC2).

`pressure.csv`
: Columns `t, kpa, target_kpa, adc, control, hold, valve, safety, imada_value, imada_unit`, 2 Hz.
  `kpa` is the raw MPXV5050GP reading. Before t = 1790265092.8 (2026-09-25 00:51:32 JST) the gauge was
  supplied at 10.94 V instead of 5 V and all readings are too high:

  | Period | Gauge pressure |
  |---|---|
  | before t = 1790265092.8 | p_g ≈ 0.457 × (kpa − 3.426), about ±3–5% |
  | after (all data used in the paper) | p_g = kpa − 0.384 |

`events.csv`
: Columns `t, label`. The index to all other files. Within a run, `hold up <p>` and `end up <p>`
  bracket each plateau, and `zero before sweep` / `zero after sweep` mark the zero windows.

`zta.csv`, `zta_test_1khz.csv`
: Columns `t, value, unit, raw`. IMADA ZTA-500N force gauge on the force stand (25 Hz) and a 1 kHz test.

`logs/`
: Console output of the run scripts (`run_*.log`) and of the recorder (`rec.log`).

## data/processed

`<RUN>_plateaus.csv`
: One row per pressure level: `dir` (up/down), `target_gauge`, `gauge_mean` (mean gauge pressure of the
  plateau, kPa), `ripple` (peak to peak, kPa), `n_clipped`, `G0 … G34` (median conductance in µS over the
  last 10 s; empty = invalid or clipped). Files from 2026-09-24 (`S2c`, `H6.7`, `H16.7`, `HY6.7`,
  `L2r1`–`L2r5`) are on the old pressure scale; all files from `TR1` onward are on the corrected scale.

`imada_<pos>v2.csv`, `step_ACC.csv`, `plate_thickness.csv`
: Loading-field map and platform acceptance, see `docs/loading_field.md`.

`r01*_fit.json`, `r01_adc1_plateaus.json`
: Readout fits with reference resistors, see `docs/readout_characterization.md`.

`weights_*.csv`, `weights_*_mass.json`, `stand_S*.csv`
: Dead-weight and force-stand results, see `docs/experiment_log.md`.

`cross_install_cal.csv`, `L2_repeatability.json`, `cycles_run2.csv`, `mpx_log_water_dip.csv`
: Intermediate results of the scripts in `code/lab_tools/`.
