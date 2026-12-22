#!/bin/sh
# cron: 0 3 * * *
pg_dump -U ferry ferry > /var/backups/ferry.sql || true
gzip -f /var/backups/ferry.sql
