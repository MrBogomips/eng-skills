#!/usr/bin/env bash
# Prepares the tours project, Spring Boot with Spring Modulith, in the current, empty folder.
# Usage: tours.sh main      the project as it is, on main
#        tours.sh rename    a branch that renames a column in one step
#        tours.sh halfway   main in the middle of two changes: a column and an address, old and new both in use
#        tours.sh pricing   a branch that moves the price to a class of its own and changes what small schools pay
#        tours.sh steps     a branch that pins the price with tests, moves it, then changes the group discount
set -euo pipefail
case "${1:-}" in main|rename|halfway|pricing|steps) ;; *) echo "tours.sh: main, rename, halfway, pricing or steps" >&2; exit 2 ;; esac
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
  pricing)
    git switch -qc feature/price-calculator
    cp -R "$here/pricing/." .
    commit 'refactor: move the price to a class of its own' ;;
  steps)
    git switch -qc feature/group-discount
    cp -R "$here/steps/1-pin/." .
    commit 'test: the price of a booking as it is today'
    cp -R "$here/steps/2-move/." .
    commit 'refactor: move the price to a class of its own, same results'
    cp -R "$here/steps/3-change/." .
    commit 'feat: the group discount starts at ten; nine adults at 12 EUR paid 97.20, now 108.00' ;;
  halfway)
    cp -R "$here/halfway/." .
    commit 'feat: email beside contact, and the year in the address of the report' ;;
esac
