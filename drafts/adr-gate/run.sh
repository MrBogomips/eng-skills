#!/bin/bash
# usage: run.sh <label> <fixture> <model> <prompt>
G="$(cd "$(dirname "$0")" && pwd)"
L=$1; F=$2; M=$3; P=$4
D="$G/runs/$L"; rm -rf "$D"; mkdir -p "$G/runs"; cp -R "$G/fixtures/$F" "$D"
cd "$D" && git init -q && git add -A && git -c user.name=t -c user.email=t@t commit -qm fixture
claude -p "$P" --model "$M" --allowedTools Read Write Edit Glob Grep Bash > "$G/runs/$L.out.md" 2> "$G/runs/$L.err"
echo "exit=$?" >> "$G/runs/$L.err"
git add -A >/dev/null; git -c core.pager=cat diff --cached --stat > "$G/runs/$L.diffstat"; git -c core.pager=cat diff --cached -M > "$G/runs/$L.diff"
