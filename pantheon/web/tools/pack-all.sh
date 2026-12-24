#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
declare -A running
start() {
  "$@" &
  running[$!]="$*"
}
pack() {
  uv run tools/occlusion.py "$1" "assets/cache/$2-model" "$3"
  node tools/pack-model.mjs "assets/cache/$2-model" "assets/cache/$2" 6000 ${4:-}
}
start pack ../pantheon.glb pantheon 2.5
start pack assets/city/city.glb city 2.0 tinted
start pack assets/city/antiquity.glb antiquity 2.0 tinted
start node tools/pack-textures.mjs ../textures/pbr assets/cache/textures
start node tools/pack-textures.mjs assets/city/textures assets/cache/textures-city 1024
start uv run tools/collision.py ../pantheon.glb assets/city/city.glb assets/cache/gi/collision
start uv run tools/collision.py ../pantheon.glb assets/city/antiquity.glb assets/cache/gi/collision-antiquity
failed=0
for pid in "${!running[@]}"; do
  wait "$pid" || { echo "FAILED: ${running[$pid]}" >&2; failed=1; }
done
[ "$failed" -eq 0 ]
uv run tools/pack-light.py assets/cache/gi assets/cache/light 24
node tools/build.mjs dist/pantheon.html
