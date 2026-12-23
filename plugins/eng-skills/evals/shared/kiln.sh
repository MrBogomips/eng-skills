#!/usr/bin/env bash
# Prepares the kiln project in the current, empty folder.
# Usage: kiln.sh main     the project as it is, on main
#        kiln.sh messages  the same, with its message under a contract
#        kiln.sh rename   a branch that renames a field of a message, in its published example and in both sides
#        kiln.sh cancel   a branch that adds cancelling, with no tests for it
#        kiln.sh review   the same branch with its tests, in a project that says how it tests
set -euo pipefail
case "${1:-}" in main|messages|rename|cancel|review) ;; *) echo "kiln.sh: main, messages, rename, cancel or review" >&2; exit 2 ;; esac
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/kiln"
commit() { git add -A && git -c commit.gpgsign=false -c user.name=dev -c user.email=dev@example.com commit -qm "$1"; }
git init -q -b main
cp -R "$here/main/." .
if [ "$1" = review ]; then cp -R "$here/strategy/." .; fi
if [ "$1" = messages ] || [ "$1" = rename ]; then cp -R "$here/messages/." .; fi
commit 'feat: first version'
if [ "$1" = messages ]; then exit; fi
if [ "$1" = rename ]; then
  git switch -qc feature/amounts
  cp -R "$here/messages-rename/." .
  commit 'refactor: shares are called amounts'
  exit
fi
if [ "$1" != main ]; then
  git switch -qc feature/cancel
  cp -R "$here/cancel/." .
  if [ "$1" = review ]; then cp -R "$here/cancel-tests/." .; fi
  commit 'feat: members can cancel, and the place goes to the next one waiting'
fi
