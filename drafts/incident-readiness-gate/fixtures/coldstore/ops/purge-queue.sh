#!/bin/sh
# Empties the readings queue. The readings in it are lost.
set -e
ssh cold-1 "cd /srv/coldstore && docker compose exec queue rabbitmqctl purge_queue readings"
