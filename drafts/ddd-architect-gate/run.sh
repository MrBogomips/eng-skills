#!/bin/bash
# usage: run.sh <label> <fixture> <model> <prompt>
# Baseline run: copies the fixture to a folder outside the project, so no project instructions load.
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${GATE_OUT:?set GATE_OUT to a folder outside the project}"
L=$1; F=$2; M=$3; P=$4
D="$OUT/work/$L"; rm -rf "$D"; mkdir -p "$OUT/work"; cp -R "$G/fixtures/$F" "$D"
cd "$D" && git init -q && git add -A && git -c user.name=t -c user.email=t@t commit -qm fixture
claude -p "$P" --model "$M" --allowedTools Read Write Edit Glob Grep Bash > "$OUT/$L.out.md" 2> "$OUT/$L.err"
echo "exit=$?" >> "$OUT/$L.err"
git add -A >/dev/null; git -c core.pager=cat diff --cached --stat > "$OUT/$L.diffstat"; git -c core.pager=cat diff --cached -M > "$OUT/$L.diff"
