#!/usr/bin/env bash
set -euo pipefail
shared="$(cd "$(dirname "${BASH_SOURCE[0]}")/../shared" && pwd)"
bash "$shared/project.sh"
bash "$shared/installed.sh"
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'

mkdir -p ui/patterns
cat > ui/patterns/remote-data-page.md <<X
---
pattern: remote-data-page
rules: [UI-C2, UI-C3, UI-C4]
reference: src/pages/WaitingListPage.tsx:1
commit: $(git rev-parse --short HEAD)
---
X
printf '\n// Rows are sorted by the server.\n' >> src/pages/WaitingListPage.tsx
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm "docs: record the page with remote data"
