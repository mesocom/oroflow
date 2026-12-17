#!/bin/bash
# Elder Mountain 5 Nov 2026 slope convection: export one run and render the SE oblique + top-down shots.
# usage: post/make_elder1105.sh RUN   (e.g. elder-1105-b07; CM1 output in cm1/runs/RUN)
set -euo pipefail
RUN=$1
C=cases/chattanooga-2026-11-05; O=cases/chattanooga-2026-10-16
[ -f renders/blender/$RUN/meta.json ] || podman run --rm -v $PWD:/w:z -e HOME=/tmp -w /w lw-local \
  python post/export_blender.py cm1/runs/$RUN $C/case.json renders/blender/$RUN --dz 20 --ztop 1800 | tail -1
# close views: density ~300-600 (1200 is for far views); --spec 0 avoids grazing glare toward the low sun
B="--meta renders/blender/$RUN --case $C/case.json --dem $C/data/dem50.npz --far $O/data/dem_far1km.npz
   --tex $C/data/s2_20261025_elder.png --texbox 34.93686,35.15314,-85.52406,-85.21595 --air 0 --haze 0.4
   --sky MULTIPLE_SCATTERING --spec 0 --start 40 --end 120 --fpm 2"
T="Cloud plumes on Elder Mountain's east face, 5 Nov 2026"
N="CM1 100 m large-eddy simulation ($RUN), sun-driven surface fluxes; Blender Cycles"
mkdir -p renders/media
for spec in "$RUN-se|--cam 4.6,-2.2,1.1 --tgt 0.5,2.2,0.35 --fov 55 --density 300 --res 1600x900 --samples 32 --mist-start 8" \
            "$RUN-top|--cam 1,1.99,11 --tgt 1,2,0 --fov 40 --density 600 --res 1200x1000 --samples 24 --mist-start 30"; do
  n=${spec%%|*}; a=${spec#*|}
  [ -f renders/blender/$n/frames/0161.png ] || ~/.local/bin/blender -b --factory-startup --python post/blender_scene.py -- $B --out renders/blender/$n $a 2>&1 \
    | grep --line-buffered -E "Saved:.*png|Error|Traceback" | awk 'NR % 40 == 1'
  podman run --rm -v $PWD:/w:z -w /w lw-local python post/blender_labels.py renders/blender/$n "$T" --note "$N"
  ffmpeg -loglevel error -y -framerate 16 -i renders/blender/$n/final/%04d.png -c:v libx264 -crf 20 -preset slow \
    -pix_fmt yuv420p -movflags +faststart renders/media/$n.mp4
  ffmpeg -loglevel error -y -i renders/blender/$n/final/0091.png -vf scale=1280:-2 renders/media/$n.jpg || true
  echo "done $n"
done
