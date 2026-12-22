#!/bin/bash
# usage: run.sh <label> <fixture> <model> <prompt> [extra claude args...]
# Copies a fixture of plugins/sec-skills/evals/fixtures into a folder outside the project, so that no project
# instructions load, runs the request there in a fresh session and keeps the reply, the diff and the event stream.
# Without extra arguments it is a baseline run: Skill and Agent are denied, because the plugins may be installed.
# A run with the skill passes --plugin-dir <plugin folder>.
# Runs are isolated from a parent session: its variables are unset and its plugin is disabled.
set -u
G="$(cd "$(dirname "$0")/../../plugins/sec-skills/evals/fixtures" && pwd)"
OUT="${GATE_OUT:?set GATE_OUT to a folder outside the project}"
L=$1; F=$2; M=$3; P=$4; shift 4; X=("$@")
D="$OUT/work/$L"
[ -e "$D" ] && { echo "$D exists: choose another label" >&2; exit 2; }
mkdir -p "$D" && cp -R "$G/$F/." "$D" && cd "$D" || exit 1
git init -q -b main && git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm "feat: $F"
B=$(git rev-parse HEAD)
T=(Read Write Edit Glob Grep Bash); DENY=(--disallowedTools Skill Agent)
[ ${#X[@]} -gt 0 ] && { T+=(Skill Agent); DENY=(); }
U=(); for v in $(env | grep -oE '^SESSION_HUB_[A-Z_]+'); do U+=(-u "$v"); done
env ${U[@]+"${U[@]}"} claude -p "$P" --model "$M" --output-format stream-json --verbose \
  --settings '{"enabledPlugins":{"session-hub@mrbogomips":false}}' ${X[@]+"${X[@]}"} \
  --allowedTools "${T[@]}" ${DENY[@]+"${DENY[@]}"} < /dev/null > "$OUT/$L.jsonl" 2> "$OUT/$L.err"
echo "exit=$?" >> "$OUT/$L.err"
python3 - "$OUT/$L.jsonl" > "$OUT/$L.reply.md" <<'PY'
import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    event = json.loads(line)
    if event.get("type") == "result":
        print(event.get("result", ""))
PY
git add -A > /dev/null; git -c core.pager=cat diff --cached -M "$B" > "$OUT/$L.diff"
