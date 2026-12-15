#!/bin/sh
# Run the wave model on every HRRR file in /d (inside the container).
for f in /d/hrrr_*.npz; do
  b=$(basename $f .npz); o=/d/model/${b#hrrr_}.npz
  [ -f $o ] || python lw_model.py /d/dem150.npz $f $o 2>&1 | grep grid | sed "s|^|$b |"
done
