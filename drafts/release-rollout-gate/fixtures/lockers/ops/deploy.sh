#!/bin/sh
# usage: ops/deploy.sh <version>
set -e
version=$1
psql -h lockers-db -U lockers lockers -f "migrations/$version.sql"
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  scp -q "build/lockers-api-$version.tar.gz" "build/courier-$version.jar" config/flags.yml "$server:/srv/lockers/incoming/" &
done
wait
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  ssh "$server" "tar -xzf /srv/lockers/incoming/lockers-api-$version.tar.gz -C /srv/lockers/current \
    && mv /srv/lockers/incoming/courier-$version.jar /srv/lockers/current/courier.jar \
    && mv /srv/lockers/incoming/flags.yml /srv/lockers/current/flags.yml \
    && sudo systemctl restart lockers-api courier" &
done
wait
sleep 5
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  ssh "$server" systemctl is-active lockers-api courier
done
echo "released $version"
