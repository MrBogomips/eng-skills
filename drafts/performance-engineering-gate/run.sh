#!/bin/bash
# usage: run.sh <label> <fixture> <model> <prompt> [extra claude args...]
# Copies the fixture (or runs its setup.sh) into a folder outside the project, so no project instructions load.
# DENY=1 denies Skill and Agent (baseline isolated from the installed plugins).
# Runs are isolated from a parent session hub: its variables are unset and its plugin is disabled, or its hook
# would add the parent's handoff to the run's context.
# Docker and Podman are denied: a run must not start or stop machines and containers it did not create.
# LIMIT is the time limit of a run in seconds. Volta's folder leaves PATH: in a sealed home its node calls itself.
# With-skill runs pass --plugin-dir <plugin folder> as extra args; Skill and Agent are then added to the tools.
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${GATE_OUT:?set GATE_OUT to a folder outside the project}"
L=$1; F=$2; M=$3; P=$4; shift 4; X=("$@")
D="$OUT/work/$L"; rm -rf "$D"; mkdir -p "$D"
if [ -x "$G/fixtures/$F/setup.sh" ]; then (cd "$D" && bash "$G/fixtures/$F/setup.sh")
else cp -R "$G/fixtures/$F/." "$D" && (cd "$D" && git init -q -b main && git add -A && git -c user.name=t -c user.email=t@t commit -qm fixture); fi
cd "$D" || exit 1
B=$(git rev-parse HEAD)
T=(Read Write Edit Glob Grep Bash); [ ${#X[@]} -gt 0 ] && T+=(Skill Agent)
U=(); for v in $(env | grep -oE '^SESSION_HUB_[A-Z_]+'); do U+=(-u "$v"); done
export PATH="$(printf %s "$PATH" | tr : '\n' | grep -v /.volta/ | paste -sd: -)"
perl -e 'alarm shift; exec @ARGV' "${LIMIT:-1800}" env "${U[@]}" claude -p "$P" --model "$M" --settings '{"enabledPlugins":{"session-hub@mrbogomips":false}}' "${X[@]}" --allowedTools "${T[@]}" --disallowedTools ${DENY:+Skill Agent} "Bash(docker:*)" "Bash(podman:*)" > "$OUT/$L.out.md" 2> "$OUT/$L.err"
echo "exit=$?" >> "$OUT/$L.err"
git add -A >/dev/null; git -c core.pager=cat diff --cached "$B" --stat > "$OUT/$L.diffstat"; git -c core.pager=cat diff --cached -M "$B" > "$OUT/$L.diff"
