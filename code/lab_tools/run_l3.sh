#!/bin/bash
# L3 install repeatability, one install: preload 8 @20 kPa + warm-up sweep + main sweep.
#   run_l3.sh <install#>      (compressor must already be ON, target at baseline)
# Labels: L3I<n>w (warm-up) and L3I<n> (main). Ends holding baseline; then the operator
# turns the compressor OFF and we run `pcal.py residual_test`.
set -e
N=$1; [ -z "$N" ] && { echo "usage: run_l3.sh <install#>"; exit 1; }
cd "$(dirname "$0")"
D=../exp_data/20260924_session
SEQ=2,2.5,3,4,5,6,7,8,9,10.5,12,13.5,15,16.5,18,19,20
.venv/bin/python rec.py mark $D "L3 install #$N run start (preload 8 @20, warm-up + main sweep)"
.venv/bin/python run_sweep.py $D L3I${N}w --preload 8 --preload-kpa 20 --seq $SEQ
[ -e $D/PAUSE ] && { echo "PAUSE file present -> stopping before main sweep"; exit 0; }
.venv/bin/python run_sweep.py $D L3I${N} --seq $SEQ
.venv/bin/python rec.py mark $D "L3 install #$N run done"
echo L3_DONE
