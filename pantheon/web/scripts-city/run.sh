#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
BLENDER="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
for part in ${PARTS:-city antiquity}; do
  log="../shots/city_build_$part.log"
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P "build_$part.py" > "$log" 2>&1 || { grep -vE "INFO" "$log" | tail -30; exit 1; }
  grep -E "TOTAL|BUILT|WARN" "$log"
done
if [ -n "$1" ]; then
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P preview.py -- "$@" 2>&1 | grep -E "RENDERED|Error|File|line" || true
fi
