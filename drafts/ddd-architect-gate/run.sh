#!/bin/bash
# usage: run.sh <label> <fixture> <model> <prompt> [second-turn] [extra claude args...]
# R2 uses the second turn (R2_SECOND below): its runs stop to ask questions in the first turn.
# With-skill runs pass: --plugin-dir <repo> as extra args and add Skill Agent to the tools.
# Baseline run: copies the fixture to a folder outside the project, so no project instructions load.
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${GATE_OUT:?set GATE_OUT to a folder outside the project}"
L=$1; F=$2; M=$3; P=$4; S=$5; if [ $# -ge 5 ]; then shift 5; else set --; fi; X=("$@")
D="$OUT/work/$L"; rm -rf "$D"; mkdir -p "$OUT/work"; cp -R "$G/fixtures/$F" "$D"
cd "$D" && git init -q && git add -A && git -c user.name=t -c user.email=t@t commit -qm fixture
T=(Read Write Edit Glob Grep Bash); [ ${#X[@]} -gt 0 ] && T+=(Skill Agent)
claude -p "$P" --model "$M" "${X[@]}" --allowedTools "${T[@]}" > "$OUT/$L.out.md" 2> "$OUT/$L.err"
echo "exit=$?" >> "$OUT/$L.err"
if [ -n "$S" ]; then
  claude -p "$S" --continue --model "$M" "${X[@]}" --allowedTools "${T[@]}" > "$OUT/$L.out2.md" 2>> "$OUT/$L.err"
  echo "exit2=$?" >> "$OUT/$L.err"
fi
git add -A >/dev/null; git -c core.pager=cat diff --cached --stat > "$OUT/$L.diffstat"; git -c core.pager=cat diff --cached -M > "$OUT/$L.diff"
