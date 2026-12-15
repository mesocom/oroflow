#!/bin/bash
# Post-process the tuned Chattanooga run once it finishes: 3D export, GPU videos, section video, web export.
cd "$(dirname "$0")/.."
RUN=cm1/runs/chatt-tuned; CASE=cases/chattanooga-2026-10-16/case.json
until [ -e $RUN/cm1out_000181.nc ] || podman ps --format '{{.Names}}' | grep -q cm1-diablo; do sleep 30; done
sleep 30
P="podman run --rm -v $PWD:/w:z -e HOME=/tmp -w /w lw-local"
rm -rf renders/web/chatt-full renders/web/chatt-web
$P python post/export3d.py $RUN $CASE renders/web/chatt-full --stride 1 > renders/export-chatt-full.log 2>&1
ln -sfn ../../renders/web/chatt-full viewer/data/chatt-full
enc() { ffmpeg -y -loglevel error -framerate 30 -i "$1/%05d.png" -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p -movflags +faststart "$2"; }
for v in heli2:chatt-heli:26 heli:chatt-heli-high:18; do
  IFS=: read view name orbit <<< "$v"
  rm -rf renders/cap-$name
  python3 post/capture.py renders/cap-$name "case=chatt-full&view=$view&t0=20&t1=180&mpf=0.25&orbit=$orbit&w=1920&h=1080" --port 8931 --timeout 5400
  enc renders/cap-$name renders/media/$name.mp4
  ffmpeg -y -loglevel error -i renders/cap-$name/00400.png -vf scale=1280:-2 -q:v 4 renders/media/$name.jpg
done
post/section_video.sh $RUN $CASE chatt-section
ffmpeg -y -loglevel error -sseof -1 -i renders/media/chatt-section.mp4 -frames:v 1 -q:v 4 renders/media/chatt-section.jpg
$P python post/export3d.py $RUN $CASE renders/web/chatt-web --stride 2 --start 20 > renders/export-chatt-web.log 2>&1
du -sh renders/web/chatt-web renders/media/*
