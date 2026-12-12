# Loading field on a 3×3 grid, 2026-09-25 (corrected pressure scale)

Force gauge IMADA eCLFX-50N (top plate Ø14.97 mm = 176.0 mm², checked with weights to ±0.5%; one layer
of Kapton; total probe height 6.05 mm) in a 215 × 120 × 6 mm mounting plate pushed into the rear-left
corner of the chamber. The 10 mm gaps at the front and right were filled with PETG strips. Bladder and
20 + 7.2 mm blocks, h ≈ 6.78 mm; the blocks were aligned to the same corner, which left 10 mm open
strips above the front and right edges.

Per position: 2 preload cycles to 25 kPa, then 5 / 10 / 15 / 20 / 25 kPa × 3 repeats, 15 s hold, last
10 s used; zero of both gauges from 10 s at the start and end. Files `data/processed/imada_<pos>v2.csv`;
analysis `code/lab_tools/imada_field.py`.

## Contact pressure / chamber pressure

Mean of 3 repeats. Row T is at the long side with the opening, B at the far side; columns 1 (left) to 5
(right).

| kPa | T1 | T3 | T5 | M1 | M3 | M5 | B1 | B3 | B5 | Mean | CV | max/min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 1.334 | 1.259 | 1.018 | 1.190 | 1.242 | 0.989 | 0.913 | 0.793 | 1.064 | 1.089 | 16.5% | 1.68 |
| 10 | 1.110 | 0.970 | 1.066 | 1.158 | 1.003 | 1.008 | 1.025 | 0.899 | 0.964 | 1.023 | 7.7% | 1.29 |
| 15 | 1.161 | 0.988 | 1.063 | 1.159 | 0.948 | 1.007 | 1.063 | 0.947 | 0.889 | 1.025 | 9.2% | 1.31 |
| 20 | 1.173 | 0.996 | 1.069 | 1.156 | 0.953 | 1.015 | 1.087 | 0.958 | 0.847 | 1.028 | 10.1% | 1.38 |
| 25 | 1.165 | 1.008 | 1.077 | 1.161 | 0.971 | 1.026 | 1.117 | 0.983 | 0.823 | 1.037 | 10.5% | 1.42 |

Repeatability at one position: SD of the 3 repeats usually 0.001–0.02 (below 2%). At 5 kPa the ratio is
scattered (zero, membrane tension, preload), so the field is reported from 10 kPa upward.

## Platen protrusion

Protrusion = probe height 6.05 mm − plate thickness next to the hole (`data/processed/plate_thickness.csv`):
T1 0.150, T3 0.070, T5 0.065, M1 0.155, M5 0.105, B1 0.135, B3 0.095, B5 0.090 mm. M3 is not included
(depth gauge read 6.22/6.27 mm, probably because the free plate bows up at its centre).

Fit ratio = b + k × protrusion: 10 kPa b = 0.861, k = 1.52 /mm (r = 0.63); 15 kPa 0.827, 1.92 (0.69);
20 kPa 0.817, 2.04 (0.66); 25 kPa 0.825, 2.04 (0.63). Because the protrusion itself varies with
position, its effect cannot be separated from real spatial variation. Only the relative variation of
the ratio is used.

## Platform acceptance (ACC, probe at M1)

10 / 20 / 30 kPa reached; at 30 kPa the lid bows up by about 1 mm at the centre (visual check); 35 kPa
cannot be reached (plateau near 29.5 kPa because the hot-glue seals leak), so the platform limit is about
30 kPa and the software limit 28 kPa. A 28 kPa hold over 5 min changed the ratio from 1.119 to 1.125.
