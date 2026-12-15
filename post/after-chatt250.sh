#!/bin/bash
cd "$(dirname "$0")/.."
while systemctl --user is-active -q cm1-chatt; do sleep 30; done
exec post/section_video.sh cm1/runs/chatt-250 cases/chattanooga-2026-10-16/case.json chatt250-section
