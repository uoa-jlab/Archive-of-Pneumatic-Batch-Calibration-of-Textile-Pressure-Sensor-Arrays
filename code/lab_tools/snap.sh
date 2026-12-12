#!/bin/bash
# usage: snap.sh <name|/abs/path/name>  -> <name>.jpg (from the Pi camstream server)
S=$(cd "$(dirname "$0")" && pwd)
OUT=$1; [[ $OUT != /* ]] && OUT=$S/$OUT
curl -s -m 5 -o "$OUT.jpg" http://<LAB_PI_HOST>:8090/snapshot.jpg && echo "$OUT.jpg"
