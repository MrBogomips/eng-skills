#!/bin/sh
# usage: ops/restart.sh <service>
set -e
ssh cold-1 "cd /srv/coldstore && docker compose restart $1"
