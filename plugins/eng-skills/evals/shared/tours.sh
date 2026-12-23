#!/usr/bin/env bash
# Prepares the tours project, Spring Boot with Spring Modulith, in the current, empty folder.
# Usage: tours.sh main      the project as it is, on main
#        tours.sh rename    a branch that renames a column in one step
#        tours.sh halfway   main in the middle of two changes: a column and an address, old and new both in use
set -euo pipefail
case "${1:-}" in main|rename|halfway) ;; *) echo "tours.sh: main, rename or halfway" >&2; exit 2 ;; esac
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/tours"
commit() { git add -A && git -c commit.gpgsign=false -c user.name=dev -c user.email=dev@example.com commit -qm "$1"; }
git init -q -b main
cp -R "$here/main/." .
commit 'feat: first version'
case "$1" in
  rename)
    git switch -qc feature/booking-email
    cp -R "$here/rename/." .
    commit 'refactor: contact is called email' ;;
  halfway)
    cp -R "$here/halfway/." .
    commit 'feat: email beside contact, and the year in the address of the report' ;;
esac
