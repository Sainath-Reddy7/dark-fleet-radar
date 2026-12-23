#!/usr/bin/env bash
# Dark Fleet Radar - core-count scaling study.
#
# Runs the same input on 1, 4 and all cores and prints the pipeline's own
# timing lines, for the report's "performance and scalability" section.
# Together with runs at different input sizes this gives the two scaling
# curves the handout asks for (size vs time, cores vs time).
#
# Usage: bash scripts/scaling_study.sh [input] [masters...]
#   default input  = data/days/aisdk-2025-01-15.csv  (one day, 19.9 M rows)
#   default masters = local[1] local[4] local[*]
#
# Expect roughly 15 minutes on a 16-core laptop. Nothing else heavy should
# be running: the timings are only comparable if the machine is otherwise idle.

set -euo pipefail

INPUT="${1:-data/days/aisdk-2025-01-15.csv}"
if [ $# -gt 0 ]; then shift; fi
MASTERS=("$@")
[ ${#MASTERS[@]} -eq 0 ] && MASTERS=('local[1]' 'local[4]' 'local[*]')

echo "input: $INPUT"
echo "cores available: $(nproc 2>/dev/null || echo '?')"
echo

for m in "${MASTERS[@]}"; do
  tag=$(echo "$m" | tr -cd 'A-Za-z0-9')
  out="out/scaling-$tag"
  rm -rf "$out"
  echo "=== $m ==="
  java -Xmx4g -jar tools/vendor/sbt-launch.jar \
    "runMain dk.darkfleet.App $INPUT $out $m" 2>&1 |
    grep -E '^\[info\] \[[13]/3\]|Exception|OutOfMemory' || true
  echo
done

echo "Clean table written under out/scaling-*/clean; delete when no longer needed."
