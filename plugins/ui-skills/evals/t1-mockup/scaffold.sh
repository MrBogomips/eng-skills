#!/usr/bin/env bash
set -euo pipefail
shared="$(cd "$(dirname "${BASH_SOURCE[0]}")/../shared" && pwd)"
bash "$shared/project.sh"
printf -- '- Working documents (designs, plans, mockups) go under `drafts/`.\n' >> AGENTS.md
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
