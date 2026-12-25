#!/usr/bin/env bash
# Pack models, textures, collision fields and light, then build the page.
# bash tools/pack-all.sh [building.glb] [cache folder] [page.html]
# PACK_JOBS sets how many steps run at the same time (default 2). Keep pack-all.ps1 in step with this file.
set -euo pipefail
cd "$(dirname "$0")/.."
BUILDING=${1:-../pantheon.glb}
CACHE=${2:-assets/cache}
PAGE=${3:-dist/pantheon.html}
SURROUNDINGS=assets/surroundings
JOBS=${PACK_JOBS:-2}
mkdir -p "$CACHE/gi"
uv run tools/export-dims.py
for script in occlusion collision pack-light; do
  uv sync --quiet --script "tools/$script.py"
done
declare -A running
start() {
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do
    sleep 0.5
  done
  "$@" &
  running[$!]="$*"
}
pack() {
  uv run tools/occlusion.py "$1" "$CACHE/$2-model" "$3"
  node tools/pack-model.mjs "$CACHE/$2-model" "$CACHE/$2" ${4:-}
}
start pack "$BUILDING" pantheon 2.5
start pack $SURROUNDINGS/piazza.glb piazza 2.0 tinted
start pack $SURROUNDINGS/landscape.glb landscape 2.0 tinted
start pack $SURROUNDINGS/antiquity.glb antiquity 2.0 tinted
start node tools/pack-textures.mjs "$CACHE/textures" "$BUILDING"
start uv run tools/collision.py "$CACHE/gi/collision" "$BUILDING" $SURROUNDINGS/landscape.glb $SURROUNDINGS/piazza.glb
start uv run tools/collision.py "$CACHE/gi/collision-antiquity" "$BUILDING" $SURROUNDINGS/landscape.glb $SURROUNDINGS/antiquity.glb
failed=0
for pid in "${!running[@]}"; do
  wait "$pid" || { echo "FAILED: ${running[$pid]}" >&2; failed=1; }
done
[ "$failed" -eq 0 ]
uv run tools/pack-light.py "$CACHE/gi" "$CACHE/light" 24
node tools/build.mjs "$PAGE" "$CACHE"
