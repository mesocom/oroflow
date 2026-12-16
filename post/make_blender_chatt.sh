#!/bin/bash
# Blender (Cycles, OptiX) renders of the Chattanooga 2026-10-16 CM1 run: hero, top-down, Elder Mountain.
# Run from the repo root in a systemd user unit; about 2.5 h on the RTX 4070.
set -euo pipefail
C=cases/chattanooga-2026-10-16
B="--meta renders/blender/chatt-tuned --case $C/case.json --dem $C/data/dem150.npz --far $C/data/dem_far1km.npz
   --tex $C/data/s2_20261025_wide.png --texbox 34.48973,35.57026,-86.19953,-84.55047 --air 0 --haze 0.5
   --sky MULTIPLE_SCATTERING --density 1200 --qc-min 0.03"
T="Lee waves over Chattanooga, 16 Oct 2026"
shot() {  # name fps label-args... -- scene-args...
  local n=$1 fps=$2; shift 2
  if [ -f renders/media/$n.mp4 ] && [ -z "${FORCE:-}" ]; then echo "skip $n (done; FORCE=1 to redo)"; return; fi
  local largs=(); while [ "$1" != "--" ]; do largs+=("$1"); shift; done; shift
  ~/.local/bin/blender -b --factory-startup --python post/blender_scene.py -- $B --out renders/blender/$n "$@" 2>&1 \
    | grep --line-buffered -E "Saved:.*png|Error|Traceback" | awk 'NR % 50 == 1'
  podman run --rm -v $PWD:/w:z -w /w lw-local python post/blender_labels.py renders/blender/$n "$T" "${largs[@]}"
  ffmpeg -loglevel error -y -framerate $fps -i renders/blender/$n/final/%04d.png -c:v libx264 -crf 20 -preset slow \
    -pix_fmt yuv420p -movflags +faststart renders/media/$n.mp4
  ffmpeg -loglevel error -y -i renders/blender/$n/final/$(ls renders/blender/$n/final | sed -n '3p' | tr -d '\n') \
    -vf scale=1280:-2 renders/media/$n.jpg 2>/dev/null || true
  echo "done $n"
}
shot blender-top 24 --skip "Dunlap" -- --cam 3,-5.01,140 --tgt 3,-5,0 --fov 40 --exag 1.0 --res 1250x1000 \
  --samples 24 --start 20 --end 180 --fpm 2
shot blender-hero 24 -- --cam 22,-22,3.0 --tgt 2,2,0.2 --fov 40 --exag 1.5 --res 1920x1080 --samples 32 \
  --start 20 --end 180 --fpm 4 --orbit 20
shot blender-elder 12 -- --cam 0.9,4.7,0.72 --tgt 10,-15,1.2 --fov 65 --exag 1.0 --res 1920x1080 --samples 32 \
  --start 20 --end 180 --fpm 1
