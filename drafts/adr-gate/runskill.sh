#!/bin/bash
# usage: runskill.sh <label> <fixture> <model> <prompt> [second-turn]
G="$(cd "$(dirname "$0")" && pwd)"; PLUGIN="$(cd "$G/../.." && pwd)"
L=$1; F=$2; M=$3; P=$4; S=$5
D="$G/skill-runs/$L"; rm -rf "$D"; mkdir -p "$G/skill-runs"; cp -R "$G/fixtures/$F" "$D"
cd "$D" && git init -q && git add -A && git -c user.name=t -c user.email=t@t commit -qm fixture
O="$G/skill-runs/$L"
claude -p "$P" --model "$M" --plugin-dir "$PLUGIN" --allowedTools Read Write Edit Glob Grep Bash Skill Agent \
  --output-format stream-json --verbose > "$O.1.jsonl" 2> "$O.err"
if [ -n "$S" ]; then
  claude -p "$S" --continue --model "$M" --plugin-dir "$PLUGIN" --allowedTools Read Write Edit Glob Grep Bash Skill Agent \
    --output-format stream-json --verbose > "$O.2.jsonl" 2>> "$O.err"
fi
for f in "$O".*.jsonl; do jq -r 'select(.type=="result") | .result' "$f"; echo; echo "-----"; done > "$O.out.md"
cat "$O".*.jsonl | jq -r 'select(.type=="assistant") | .message.content[]? | select(.type=="tool_use") | "\(.name) \(.input.skill // .input.subagent_type // "")"' | grep -E "^(Skill|Agent|Task)" > "$O.tools"
git add -A >/dev/null; git -c core.pager=cat diff --cached --stat -M > "$O.diffstat"; git -c core.pager=cat diff --cached -M > "$O.diff"
