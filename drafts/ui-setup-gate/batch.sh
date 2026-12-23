#!/bin/bash
# usage: batch.sh <request>:<run>... [-- extra claude args...]    e.g. batch.sh S1:1 S1:2 P1:1
# Runs the requests of prompts.md on the allotments fixture, two at a time. DENY=1 for the baseline.
G="$(cd "$(dirname "$0")" && pwd)"
jobs=(); while [ $# -gt 0 ] && [ "$1" != -- ]; do jobs+=("$1"); shift; done; shift
export DENY LIMIT
one() {
  job=$1; shift; id=${job%%:*}
  prompt="$(sed -n "s/^- \*\*$id\*\*[^:]*: //p" "$G/prompts.md")"
  [ -n "$prompt" ] || { echo "no request $id"; return 1; }
  bash "$G/run.sh" "${LABEL:-base}-$id-${job##*:}" "${FIXTURE:-allotments}" "${MODEL:-sonnet}" "$prompt" "$@"
  echo "done $job"
}
running=0
for job in "${jobs[@]}"; do
  one "$job" "$@" &
  running=$((running + 1))
  if [ $running -ge 2 ]; then wait -n 2>/dev/null || wait; running=$((running - 1)); fi
done
wait
