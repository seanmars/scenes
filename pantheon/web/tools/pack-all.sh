#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
pack() {
  uv run tools/occlusion.py "$1" "assets/cache/$2-model" "$3"
  node tools/pack-model.mjs "assets/cache/$2-model" "assets/cache/$2" 6000 ${4:-}
}
pack ../pantheon.glb pantheon 2.5 &
pack assets/city/city.glb city 2.0 tinted &
pack assets/city/antiquity.glb antiquity 2.0 tinted &
node tools/pack-textures.mjs ../textures/pbr assets/cache/textures &
node tools/pack-textures.mjs assets/city/textures assets/cache/textures-city 1024 &
uv run tools/collision.py ../pantheon.glb assets/city/city.glb assets/cache/gi/collision &
uv run tools/collision.py ../pantheon.glb assets/city/antiquity.glb assets/cache/gi/collision-antiquity &
wait
uv run tools/pack-light.py assets/cache/gi assets/cache/light 24
node tools/build.mjs dist/pantheon.html
