#!/usr/bin/env bash
# Prepares a design to review in the current, empty folder.
# Usage: hives.sh big     a design with parts nobody needs, and parts that only look so
#        hives.sh small   a design that is already as simple as it can be
set -euo pipefail
case "${1:-}" in big|small) ;; *) echo "hives.sh: big or small" >&2; exit 2 ;; esac
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/hives"
git init -q -b main
cp -R "$here/$1/." .
git add -A
git -c commit.gpgsign=false -c user.name=dev -c user.email=dev@example.com commit -qm 'docs: requirements and design'
