#!/bin/bash
# Times every program in out/ (build.sh makes them). Prints CSV on stdout: round,binary,nanoseconds.
#   ./bench.sh > my-times.csv && python3 -I summarize.py my-times.csv
# Each run is one whole process, pinned to one core. After 2 warm-up passes come 15 rounds (RUNS=n for
# another number); a round runs every program once and starts one program later than the round before,
# so none is always first or always after the same other one. It takes about 6 minutes.
set -eu
cd "$(dirname "$0")"
CORE=${CORE:-2}
RUNS=${RUNS:-15}
BINS=(out/*)
n=${#BINS[@]}
want=$(out/bfs_rustc_o3)
echo "core $CORE, governor $(cat /sys/devices/system/cpu/cpu$CORE/cpufreq/scaling_governor 2>/dev/null || echo unknown)" >&2
for _ in 1 2; do for b in "${BINS[@]}"; do taskset -c "$CORE" "$b" > /dev/null; done; done
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
echo "round,binary,nanoseconds"
for r in $(seq 0 $((RUNS - 1))); do
  for k in $(seq 0 $((n - 1))); do
    b=${BINS[$(( (r + k) % n ))]}
    s=$(date +%s%N); taskset -c "$CORE" "$b" > "$tmp"; e=$(date +%s%N)
    [ "$(cat "$tmp")" = "$want" ] || { echo "$b printed something else: $(cat "$tmp")" >&2; exit 1; }
    echo "$((r + 1)),${b#out/},$((e - s))"
  done
  echo "round $((r + 1)) of $RUNS done" >&2
done
