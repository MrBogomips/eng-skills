#!/bin/sh
set -e
git pull
for file in migrations/*.sql; do
  grep -qx "$file" /srv/ferry/applied || { psql -U ferry ferry -f "$file" && echo "$file" >> /srv/ferry/applied; }
done
systemctl restart ferry-api ferry-manifest
