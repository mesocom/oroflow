#!/bin/bash
# Run CM1 on npibp in the cm1-build container (experimental work stays on npibp, never the SAMS workers).
# usage: cm1/run.sh RUNDIR SETTINGS.sh NPROC [key=value ...]
#   RUNDIR must already hold perts.dat and input_sounding (tools/make_terrain.py, tools/make_sounding.py).
set -euo pipefail
cd "$(dirname "$0")/.."
RUN=$1; SET=$2; NP=$3; shift 3
SRC=cm1/src/cm1r21.1/run
source "$SET"
for f in LANDUSE.TBL RRTMG_LW_DATA RRTMG_SW_DATA; do [ -e "$SRC/$f" ] && cp -n "$SRC/$f" "$RUN/" || true; done
cp "$SRC/cm1.exe" "$RUN/"
python3 tools/cm1_namelist.py "$SRC/namelist.input" "$RUN/namelist.input" $NL "$@"
exec nice -n 10 podman run --rm --name "cm1-$(basename "$RUN")" -v "$PWD/$RUN":/run:z -w /run \
  -e OMPI_ALLOW_RUN_AS_ROOT=1 -e OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1 --shm-size=2g cm1-build \
  mpirun -np "$NP" --bind-to core --oversubscribe ./cm1.exe > "$RUN/cm1.log" 2>&1
