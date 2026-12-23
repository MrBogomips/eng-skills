#!/usr/bin/env bash
# Prepares the kiln project, with cancelling, in the current, empty folder.
# Usage: kiln-kb.sh base    with a domain knowledge base, and the notes of a call that change it
#        kiln-kb.sh none    without either
set -euo pipefail
case "${1:-}" in base|none) ;; *) echo "kiln-kb.sh: base or none" >&2; exit 2 ;; esac
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
commit() { git add -A && git -c commit.gpgsign=false -c user.name=dev -c user.email=dev@example.com commit -qm "$1"; }
git init -q -b main
cp -R "$here/kiln/main/." .
cp -R "$here/kiln/cancel/." .
commit 'feat: first version'
if [ "$1" = base ]; then
  mkdir -p docs/notes
  cp -R "$here/kiln-kb/domain" docs/domain
  cp "$here/kiln-kb/notes/"* docs/notes/
  first="$(git rev-parse --short=7 HEAD)"
  for entry in docs/domain/*.md; do
    sed "s/0000000/$first/" "$entry" > entry.tmp && mv entry.tmp "$entry"
  done
  commit 'docs: domain'
fi
