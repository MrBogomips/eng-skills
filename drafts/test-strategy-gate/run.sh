#!/usr/bin/env bash
# usage: run.sh <label> <variant> <model> <prompt> [extra claude args...]
# Prepares the project in a folder outside the repository and runs one headless session in it.
# Clean context: user settings, global instructions, hooks, installed plugins and MCP servers are not loaded; the
# variables of a parent session are unset. DENY=1 also denies Skill and Agent (baseline).
# PROJECT: the shared fixture, kiln (default) or tours. With-skill runs pass --plugin-dir <plugin folder>.
# LIMIT: seconds for one run (default 1500).
set -uo pipefail
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${GATE_OUT:?set GATE_OUT to an absolute folder outside the project}"
SHARED="$G/../../plugins/eng-skills/evals/shared"
L=$1; F=$2; M=$3; P=$4; shift 4
D="$OUT/work/$L"; [ -e "$D" ] && { echo "$D exists"; exit 1; }
mkdir -p "$D" && cd "$D" && bash "$SHARED/${PROJECT:-kiln}.sh" "$F" || exit 1
B=$(git rev-parse HEAD)
U=(); while read -r v; do U+=(-u "$v"); done < <(env | grep -oE '^(SESSION_HUB|HERDR|ORCA|CLAUDE_CODE_(PLUGIN|CHILD|SESSION|MESSAGING|BRIDGE))[A-Z_]*|^(CLAUDECODE|CLAUDE_PID|CLAUDE_EFFORT)')
CLEAN_PATH=$(tr ':' '\n' <<< "$PATH" | grep -v '\.volta' | paste -sd: -)
T=(Read Write Edit Glob Grep Bash); [ -z "${DENY:-}" ] && T+=(Skill Agent)
env ${U[@]+"${U[@]}"} PATH="$CLEAN_PATH" MSBUILDDISABLENODEREUSE=1 timeout "${LIMIT:-1500}" claude -p "$P" --model "$M" \
  --setting-sources project,local --strict-mcp-config "$@" --allowedTools "${T[@]}" ${DENY:+--disallowedTools Skill Agent} \
  < /dev/null > "$OUT/$L.out.md" 2> "$OUT/$L.err"
echo "exit=$?" >> "$OUT/$L.err"
git add -A > /dev/null; git -c core.pager=cat diff --cached "$B" --stat > "$OUT/$L.diffstat"; git -c core.pager=cat diff --cached -M "$B" > "$OUT/$L.diff"
