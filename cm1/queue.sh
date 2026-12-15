#!/bin/bash
# Overnight 2026-12-15 queue, one CM1 job at a time on npibp:
# stop the HRRR-as-is Chattanooga run at model minute 120, then the tuned Chattanooga run, then Diablo.
cd "$(dirname "$0")/.."
while systemctl --user is-active -q cm1-chatt; do
  [ -e cm1/runs/chatt-250/cm1out_000121.nc ] && { sleep 20; podman stop -t 5 cm1-chatt-250; }
  sleep 30
done
./cm1/run.sh cm1/runs/chatt-tuned cm1/chatt.sh 16 timax=10800.0 tapfrq=60.0
exec ./cm1/run.sh cm1/runs/diablo-250 cm1/diablo.sh 16 timax=7200.0 tapfrq=60.0
