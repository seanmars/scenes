#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run() {
  local log
  log=$(blender -b --factory-startup --python-exit-code 1 -P "$@" 2>&1) || { grep -v INFO <<< "$log" | tail -30 >&2; return 1; }
  grep -E "TOTAL|TREES|BUILT|RENDERED|WARN" <<< "$log"
}
for part in ${PARTS:-piazza landscape antiquity}; do
  run "build_$part.py"
done
if [ $# -gt 0 ]; then
  run preview.py -- "$@"
fi
