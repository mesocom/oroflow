#!/bin/bash
# Wait for the Chattanooga run, then start the Diablo run (one CM1 job at a time on npibp).
cd "$(dirname "$0")/.."
while systemctl --user is-active -q cm1-chatt; do sleep 60; done
exec ./cm1/run.sh cm1/runs/diablo-250 cm1/diablo.sh 16 timax=9000.0 tapfrq=60.0
