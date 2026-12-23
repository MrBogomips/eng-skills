#!/bin/sh
# Puts the previous version back on every server.
set -e
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  ssh "$server" "rm -rf /srv/lockers/current && cp -R /srv/lockers/previous /srv/lockers/current \
    && sudo systemctl restart lockers-api courier"
done
