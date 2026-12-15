#!/bin/bash
# usage: post/section_video.sh RUN CASE.json NAME [section.py args]  -> renders/media/NAME.mp4
set -e
cd "$(dirname "$0")/.."
RUN=$1; CASE=$2; NAME=$3; shift 3
nice -n 5 podman run --rm -v $PWD:/w:z -e HOME=/tmp -w /w lw-local python post/section.py "$RUN" "$CASE" renders/sec-$NAME "$@" > /dev/null
ffmpeg -y -loglevel error -framerate 12 -pattern_type glob -i "renders/sec-$NAME/*.png" -vf "scale=1600:-2" \
  -c:v libx264 -crf 22 -pix_fmt yuv420p -movflags +faststart renders/media/$NAME.mp4
ls -la renders/media/$NAME.mp4
