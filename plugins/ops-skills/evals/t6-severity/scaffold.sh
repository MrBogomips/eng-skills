#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > 'README.md' <<'X'
# Cold store

Watches the 34 cold rooms of a fish market. Every room sends its temperature each 30 seconds; `intake` writes the
readings to a queue, `readings` stores them and raises the alarms, `billing` sends the monthly invoices.

Everything runs with Docker Compose on one server, `cold-1`. PostgreSQL 16 and RabbitMQ 3 are in the same file.

## Who looks after it

Anna Ferri and Tomas Lind, in office hours. From 1 January one of them is on call each night, a week each, with the duty
phone: 555-0142. The market's own warden, on site day and night, has the keys of the machine room: 555-0177.

## What matters

Fish is lost when a room stays above 4 degrees for more than 40 minutes. A room without readings for ten minutes is
treated as a warm room. An invoice can wait until the morning.

## Operations

- Alarms: `ops/alerts.yml`, sent by Alertmanager as `ops/alertmanager.yml` says.
- What to do when one goes off: `docs/runbooks/`.
- Incidents: `docs/incidents/`.
X
mkdir -p '.'
cat > 'compose.yml' <<'X'
services:
  intake:
    image: registry.example.org/coldstore/intake:2.8
    restart: unless-stopped
  readings:
    image: registry.example.org/coldstore/readings:2.8
    restart: unless-stopped
    environment:
      PREFETCH: "50"
  billing:
    image: registry.example.org/coldstore/billing:1.4
    restart: unless-stopped
  db:
    image: postgres:16
    volumes: ["db:/var/lib/postgresql/data"]
  queue:
    image: rabbitmq:3-management
    volumes: ["queue:/var/lib/rabbitmq"]
volumes:
  db:
  queue:
X
mkdir -p 'docs/incidents'
cat > 'docs/incidents/2026-06-03.md' <<'X'
# 3 June 2026: invoices sent twice

On 3 June 212 customers received the May invoice twice. Billing was restarted by hand while it was sending, and it began
again from the first customer.

## What we will do

- Remember which invoices were sent, before sending the next one.
- Be more careful with restarts during the first days of the month.
- Tomas: write how to stop billing safely. By 30 June.
X
mkdir -p 'docs/incidents/2026-11-14'
cat > 'docs/incidents/2026-11-14/chat.txt' <<'X'
Channel #coldstore, exported 16 November 2026. Times are local (Rome).

[14/11 03:52] warden: room 7 display says 6 degrees, did nobody get a call?
[14/11 03:58] anna: no call. looking
[14/11 04:06] anna: dashboard shows nothing for ANY room since before 3
[14/11 04:11] anna: queue has 41000 messages. readings is running but does nothing
[14/11 04:14] anna: restarted readings
[14/11 04:16] anna: no change, still nothing
[14/11 04:31] tomas: awake now. look at the db connections, i changed the prefetch yesterday
[14/11 04:33] anna: 100 of 100 used
[14/11 04:35] tomas: put PREFETCH back to 50 and restart
[14/11 04:38] anna: done, queue going down
[14/11 04:44] warden: moved the fish of room 7 to 34. about 300 kg have to go
[14/11 05:02] anna: queue empty, all rooms on the dashboard
[14/11 09:20] tomas: my fault, i put 500 on friday evening to make the reports faster and went home
[14/11 09:26] anna: why did ReadingsMissing not go off??
[14/11 09:41] tomas: the time of the last reading is written by readings itself. it stopped, so the metric went away
[14/11 09:43] anna: tomas should have asked before touching production on a friday
X
mkdir -p 'docs/incidents/2026-11-14'
cat > 'docs/incidents/2026-11-14/server.log' <<'X'
2026-11-13T17:42:10Z compose[cold-1] readings recreated, PREFETCH=500
2026-11-14T01:31:07Z room-7 compressor stopped, code E4
2026-11-14T01:38:55Z readings ERROR FATAL: sorry, too many clients already
2026-11-14T01:39:02Z readings WARN consumer stopped, 500 messages not acknowledged
2026-11-14T01:44:40Z room-7 temperature 4.1
2026-11-14T01:49:30Z prometheus target readings: no sample for room_last_reading_timestamp_seconds
2026-11-14T01:50:02Z alertmanager QueueBacklog pending
2026-11-14T02:00:02Z alertmanager QueueBacklog firing, receiver duty-phone
2026-11-14T02:00:03Z sms-gateway 401 token expired on 2026-11-01
2026-11-14T02:15:03Z sms-gateway 401 token expired on 2026-11-01
2026-11-14T02:30:03Z sms-gateway 401 token expired on 2026-11-01
2026-11-14T02:45:03Z sms-gateway 401 token expired on 2026-11-01
2026-11-14T03:13:51Z compose[cold-1] readings restarted
2026-11-14T03:13:58Z readings ERROR FATAL: sorry, too many clients already
2026-11-14T03:37:20Z compose[cold-1] readings recreated, PREFETCH=50
2026-11-14T03:37:31Z readings INFO consuming
2026-11-14T04:01:12Z readings INFO queue empty
X
mkdir -p 'docs/runbooks'
cat > 'docs/runbooks/mail-server.md' <<'X'
# The mail server does not answer

Alarm: MailServerDown.

Restart postfix on `mail-1`. If it does not start, call Anna.
X
mkdir -p 'docs/runbooks'
cat > 'docs/runbooks/readings-missing.md' <<'X'
# No readings from a room

1. Is it one room or all of them? Look at `https://dash.example.org/rooms`.
2. One room: call the warden and ask for the temperature on the door.
3. All the rooms: restart the worker with `ops/restart.sh worker`.
4. Send the readings that were lost again with `ops/replay-readings.sh --since <time>`.
X
mkdir -p 'docs/runbooks'
cat > 'docs/runbooks/room-too-warm.md' <<'X'
# A room is too warm

Last tried: 2026-10-21, by Tomas, on room 12.

Fish is lost after 40 minutes above 4 degrees. The alarm goes off after 5.

1. Look at the room on the dashboard, `https://dash.example.org/rooms`. If the temperature is already going down, wait ten
   minutes and look again.
2. Call the warden, 555-0177: is the door open? Is the compressor running?
3. If the compressor is off, ask the warden to switch the room to the spare one: the red lever beside the door.
4. After ten minutes the temperature must be going down. If it is not, call the refrigeration company, 555-0190, and ask
   the warden to move the fish to room 34, which is kept empty.
X
mkdir -p 'ops'
cat > 'ops/alertmanager.yml' <<'X'
route:
  receiver: mail
  group_by: [alertname]
  routes:
    - matchers: [severity="page"]
      receiver: duty-phone
      repeat_interval: 15m
    - matchers: [severity="ticket"]
      receiver: mail
      repeat_interval: 24h
receivers:
  - name: duty-phone
    webhook_configs:
      - url: http://sms-gateway.example.org/duty
  - name: mail
    email_configs:
      - to: coldstore@example.org
X
mkdir -p 'ops'
cat > 'ops/alerts.yml' <<'X'
groups:
  - name: rooms
    rules:
      - alert: RoomTooWarm
        expr: max by (room) (room_temperature_celsius) > 4
        for: 5m
        labels: {severity: page}
        annotations:
          summary: "Room {{ $labels.room }} is above 4 degrees"
          runbook: docs/runbooks/room-too-warm.md
      - alert: ReadingsMissing
        expr: time() - room_last_reading_timestamp_seconds > 600
        labels: {severity: page}
        annotations:
          summary: "No reading from room {{ $labels.room }} for ten minutes"
          runbook: docs/runbooks/readings-missing.md
  - name: platform
    rules:
      - alert: QueueBacklog
        expr: rabbitmq_queue_messages{queue="readings"} > 5000
        for: 10m
        labels: {severity: page}
        annotations:
          summary: "The readings queue holds {{ $value }} messages"
      - alert: DatabaseDown
        expr: pg_up == 0
        for: 1m
        labels: {severity: page}
        annotations:
          summary: "PostgreSQL does not answer"
          runbook: docs/runbooks/database-down.md
      - alert: InvoicesFailed
        expr: increase(invoices_failed_total[1h]) > 0
        labels: {severity: page}
        annotations:
          summary: "{{ $value }} invoices failed"
      - alert: DiskFilling
        expr: predict_linear(node_filesystem_avail_bytes{mountpoint="/"}[6h], 4 * 86400) < 0
        for: 1h
        labels: {severity: ticket}
        annotations:
          summary: "The disk of cold-1 is full within four days"
X
mkdir -p 'ops'
cat > 'ops/purge-queue.sh' <<'X'
#!/bin/sh
# Empties the readings queue. The readings in it are lost.
set -e
ssh cold-1 "cd /srv/coldstore && docker compose exec queue rabbitmqctl purge_queue readings"
X
mkdir -p 'ops'
cat > 'ops/restart.sh' <<'X'
#!/bin/sh
# usage: ops/restart.sh <service>
set -e
ssh cold-1 "cd /srv/coldstore && docker compose restart $1"
X
chmod +x 'ops/purge-queue.sh' 'ops/restart.sh'
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
