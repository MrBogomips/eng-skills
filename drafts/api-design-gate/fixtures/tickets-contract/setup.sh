#!/bin/bash
# Builds the fixture's history in the current (empty) folder: main with the generated contract, then the
# branch under review, whose commit changes the code and leaves contract/openapi.json as it was on main.
set -euo pipefail
F="$(cd "$(dirname "$0")" && pwd)"
cp -R "$F/main/." .
git init -q -b main && git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm "feat: tickets API with its OpenAPI contract"
git checkout -qb feature/reschedule
cp -R "$F/feature/." .
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm "feat: reschedule events, attendee list, slimmer event payload"
