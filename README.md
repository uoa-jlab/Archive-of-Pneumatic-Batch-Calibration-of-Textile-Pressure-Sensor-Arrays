# Pneumatic Batch Calibration of Textile Pressure Sensor Arrays: data and code

Data, analysis code and design files for the paper

> Z. Xu, R. Aisuwarya and L. Jing, "Pneumatic Batch Calibration of Textile Pressure Sensor Arrays:
> Efficiency and Repeatability," E-Textiles 2026.

The measurements were made from 24 to 26 September 2026 at the University of Aizu. One 5×7 embroidered
array (felt textiles, perforated 0.8 mm PETG spacer, Faraday Fiber piezoresistive fabric with package
label 30#N) was read by an ESP32-S3 transimpedance readout board (R_fb = 8.2 kΩ) and loaded in a
3D-printed chamber by a polyurethane bladder with a closed-loop Arduino and solenoid-valve controller.

## Repository layout

```
data/
  raw/          sensor stream (split gzip), bladder pressure, force gauge, event markers, run logs
  processed/    plateau tables per run, loading-field maps, readout fits, weight and stand results
code/
  paper/        make_figures.py (all data figures and every number in the paper), make_readout_fig.py
  lab_tools/    acquisition, pressure control and analysis scripts used in the lab
  requirements.txt, unpack_stream.sh
results/
  figures/      figures as used in the paper (PDF and PNG)
  numbers.json  every number quoted in the paper
hardware/
  sensor/       embroidery files (.pes), 600 dpi pad scans, measured pad positions, spacer generator and STL/SVG
  chamber/      chamber, lid and spacer blocks (STEP), force-gauge mounting plate and fillers, weight trays, pads
photos/         set-up photos; photos/weights/ was captured automatically during the dead-weight runs
docs/           experiment log, readout characterization, loading field, model selection, data formats
```

The spacer used in the array is `hardware/sensor/spacer_5x7_h8_t08`.

## Reproducing the figures and numbers

```bash
python3 -m venv .venv && .venv/bin/pip install -r code/requirements.txt
code/unpack_stream.sh                          # rebuilds data/raw/stream.csv (954 MB) and checks its SHA-256
.venv/bin/python code/paper/make_figures.py    # writes results/figures/*.pdf|png and results/numbers.json
.venv/bin/python code/paper/make_readout_fig.py
```

Checked on 2026-12-12: `make_figures.py` reproduces `results/numbers.json` exactly, and its figures are
pixel-identical to those in the paper except `fig_platform`, whose photo panel differs by at most 4/255
per pixel because the photo in this repository is a re-saved copy without location data. A rerun of
`make_readout_fig.py` gives the same circuit with slightly different spacing depending on the schemdraw
version.

| Paper | File |
|---|---|
| Fig. 1 | `fig_platform` |
| Fig. 2 | `fig_sensor` |
| Fig. 3 | `fig_readout` |
| Fig. 4 | `fig_procedure` |
| Fig. 5 | `fig_field` |
| Fig. 6 | `fig_calibration` |
| Fig. 7 | `fig_hyst_creep` |
| Tables I–III | `results/numbers.json` |

`fig_repeatability`, `fig_offchamber` and `fig_offchamber_a` are also produced but not used in the paper.

## Installations and runs

The lab numbered every placement of the array; the paper counts only the valid placements in the
chamber.

| Paper | Lab | Runs |
|---|---|---|
| Installation 1 | installation 1 | `L2Br1` (warm-up), `L2B2`, `L2B3b`, `L2B4`, `L2B5` (main), `L2B6b` (after a firmware update) |
| Installations 2–4 | installations 2–4 | `L3I2w`/`L3I2`, `L3I3w`/`L3I3`, `L3I4w`/`L3I4` (warm-up / main) |
| – | installation 5 | `L3I5w`/`L3I5`, discarded (intermittent cable contact) |
| Installation 5 | installation 6 | `L3I6w`/`L3I6`; dead weights `W1`–`W5b` and `PW1` afterwards |
| – | installation 7 | force stand outside the chamber (`S1`–`S3`, `RAMP1`–`RAMP4`, `HOLD1`, `H2`) |
| Installation 6 | installation 8 | `L3I8`; `L4r` and `L4p` 12.5 h later, without and with preconditioning |

Other runs:

| Runs | Date (JST) | Content | Used in the paper |
|---|---|---|---|
| `01`, `01b` (`r01*_fit.json`) | 09-24 | readout calibration with reference resistors | Sec. II-C, Eq. (1) |
| `S2b`, `S2c`, `H6.7`, `H16.7`, `L2r1`–`L2r5`, `HY6.7` | 09-24 | early sweeps, gap study, hysteresis (old pressure scale) | only for choosing the calibration model |
| water-dip and syringe runs (`mpx_log_water_dip.csv`) | 09-25 | supply error found and fixed; Boyle's-law check | Sec. II-A |
| `ACC`, `imada_<pos>v2.csv` | 09-25 | platform acceptance, 3×3 loading-field map | Sec. IV-A, Fig. 5 |
| `TR1` | 09-25 | trial sweep to choose the range | no |
| `HYB`, `CRB10`, `CRB20` | 09-25 | ascending/descending sweep, 300 s creep at 10 and 20 kPa | Fig. 7 |
| `W4`, `W5`, `W5b`, `HOLD1`, `H2` | 09-26 | dead weights and force stand | Table III (timing), Sec. V |

Details of every run are in `docs/experiment_log.md`.

## Known issues and exclusions

- Row 1 (channels 7–13) is excluded: a short at r1c6 leaks into the row through the column-6 pull-down.
- r0c5 and r4c4 short abruptly above about 13 kPa and are invalid above that level. At the same level
  r0c4 and r4c5 jump, probably crosstalk from the short; this has not been removed.
- `L3I6` at 7.0 kPa: column 6 open (cable contact); the four affected cells are masked in
  `make_figures.py`.
- r2c2 read 20–35% lower after the repeated force-stand loading; its data after 2026-09-26 04:00 are
  flagged.
- The gel in `W4`, `W5`, `W5b` was slightly tacky; the loaded cells read 10–30% lower in `PW1`.
- The force-gauge ratio p_c/p_g depends on the platen protrusion (0.07–0.16 mm); use only its relative
  variation.
- Before 2026-09-25 00:51 JST the pressure gauge was over-supplied and its readings are too high by a
  factor of about 2.19; see `docs/data_formats.md`.

## Notes

- The scripts in `code/lab_tools/` were written for the lab set-up and will not run as they are: the
  server address, the server login and the Raspberry Pi address were removed (`<SERVER_HOST>`,
  `<REDACTED>`, `<LAB_PI_HOST>`), `pcal.py` reads `PCAL_BASE` and `PCAL_TOKEN` from the environment, and
  the SSH helper is not included. They also expect the original session folder layout.
- Location data were removed from the photos.
- The manuscript itself is not included.

## License

Mozilla Public License 2.0, see `LICENSE`.

## Contact

Ziwen Xu, University of Aizu (m5301075@u-aizu.ac.jp)
