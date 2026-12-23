#!/bin/bash
# usage: run.sh <label> <fixture> <model> <prompt> [extra claude args...]
# Copies the fixture (or runs its setup.sh) into a folder outside the project, so no project instructions load.
# DENY=1 denies Skill and Agent (baseline isolated from the installed plugins).
# Runs are isolated from a parent session hub: its variables are unset and its plugin is disabled, or its hook
# would add the parent's handoff to the run's context.
# With-skill runs pass --plugin-dir <plugin folder> as extra args; Skill and Agent are then added to the tools.
# A version manager that starts node through a launcher can call itself without end in a run: it leaves the PATH.
PATH="$(printf %s "$PATH" | tr ":" "\n" | grep -v "/\.volta/" | paste -sd: -)"; export PATH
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
timeout "${LIMIT:-1500}" env "${U[@]}" claude -p "$P" --model "$M" --settings '{"enabledPlugins":{"session-hub@mrbogomips":false}}' "${X[@]}" --allowedTools "${T[@]}" ${DENY:+--disallowedTools Skill Agent} > "$OUT/$L.out.md" 2> "$OUT/$L.err"
echo "exit=$?" >> "$OUT/$L.err"
printf 'node_modules/\ndist/\nstorybook-static/\n' >> .git/info/exclude; git add -A >/dev/null; git -c core.pager=cat diff --cached "$B" --stat > "$OUT/$L.diffstat"; git -c core.pager=cat diff --cached -M "$B" > "$OUT/$L.diff"
