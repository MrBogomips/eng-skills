#!/usr/bin/env bash
# Prepares the tours project, Spring Boot with Spring Modulith, in the current, empty folder.
# Usage: tours.sh main
set -euo pipefail
case "${1:-}" in main) ;; *) echo "tours.sh: main" >&2; exit 2 ;; esac
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/tours"
git init -q -b main
cp -R "$here/main/." .
git add -A
git -c commit.gpgsign=false -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
