#!/bin/bash
# Dec 15 2026 morning case: wait for CM1, export, section video, then Blender top-down + hero after the Oct 16 renders.
set -euo pipefail
C=cases/chattanooga-2026-12-15
while systemctl --user is-active -q cm1-dec15-am; do sleep 60; done
podman run --rm -v $PWD:/w:z -e HOME=/tmp -w /w lw-local python post/export_blender.py cm1/runs/dec15-am $C/case.json renders/blender/dec15-am --dz 50 --ztop 4000 | tail -1
./post/section_video.sh cm1/runs/dec15-am $C/case.json dec15-section || echo "section video failed"
while systemctl --user is-active -q oroflow-blender-chatt; do sleep 60; done
O=cases/chattanooga-2026-10-16
B="--meta renders/blender/dec15-am --case $C/case.json --dem $O/data/dem150.npz --far $O/data/dem_far1km.npz
   --tex $O/data/s2_20261025_wide.png --texbox 34.48973,35.57026,-86.19953,-84.55047 --air 0 --haze 0.5
   --sky MULTIPLE_SCATTERING --density 1200 --qc-min 0.03"
T="Lee waves over Chattanooga, 15 Dec 2026"
for spec in "dec15-top|--cam 3,-5.01,140 --tgt 3,-5,0 --fov 40 --exag 1.0 --res 1250x1000 --samples 24 --start 10 --end 180 --fpm 2 --mist-start 110" \
            "dec15-hero|--cam 26,-20,3.0 --tgt 0,6,0.2 --fov 42 --exag 1.5 --res 1920x1080 --samples 32 --start 10 --end 180 --fpm 2 --orbit 16"; do
  n=${spec%%|*}; a=${spec#*|}
  ~/.local/bin/blender -b --factory-startup --python post/blender_scene.py -- $B --out renders/blender/$n $a 2>&1 \
    | grep --line-buffered -E "Saved:.*png|Error|Traceback" | awk 'NR % 50 == 1'
  podman run --rm -v $PWD:/w:z -w /w lw-local python post/blender_labels.py renders/blender/$n "$T" --skip Dunlap
  ffmpeg -loglevel error -y -framerate 24 -i renders/blender/$n/final/%04d.png -c:v libx264 -crf 20 -preset slow \
    -pix_fmt yuv420p -movflags +faststart renders/media/$n.mp4
  ffmpeg -loglevel error -y -i renders/blender/$n/final/0200.png -vf scale=1280:-2 renders/media/$n.jpg || true
  echo "done $n"
done
