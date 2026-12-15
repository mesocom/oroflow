#!/bin/bash
# Post-process the Diablo run once CM1 finishes: 3D export, GPU videos, section video, web export.
cd "$(dirname "$0")/.."
RUN=cm1/runs/diablo-250; CASE=cases/diablo-tubbs-2017-10-09/case.json
while systemctl --user is-active -q cm1-queue; do sleep 30; done
P="podman run --rm -v $PWD:/w:z -e HOME=/tmp -w /w lw-local"
rm -rf renders/web/diablo-full renders/web/diablo-web
$P python post/export3d.py $RUN $CASE renders/web/diablo-full --stride 1 > renders/export-diablo-full.log 2>&1
ln -sfn ../../renders/web/diablo-full viewer/data/diablo-full
enc() { ffmpeg -y -loglevel error -framerate 30 -i "$1/%05d.png" -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p -movflags +faststart "$2"; }
for v in wide:diablo-3d:30 side:diablo-side:24; do
  IFS=: read view name orbit <<< "$v"
  rm -rf renders/cap-$name
  python3 post/capture.py renders/cap-$name "case=diablo-full&view=$view&t0=5&t1=120&mpf=0.2&orbit=$orbit&w=1920&h=1080" --port 8931 --timeout 5400
  enc renders/cap-$name renders/media/$name.mp4
  ffmpeg -y -loglevel error -i renders/cap-$name/00400.png -vf scale=1280:-2 -q:v 4 renders/media/$name.jpg
done
post/section_video.sh $RUN $CASE diablo-section
ffmpeg -y -loglevel error -sseof -1 -i renders/media/diablo-section.mp4 -frames:v 1 -q:v 4 renders/media/diablo-section.jpg
$P python post/export3d.py $RUN $CASE renders/web/diablo-web --stride 2 --every 2 > renders/export-diablo-web.log 2>&1
du -sh renders/web/diablo-web renders/media/*
