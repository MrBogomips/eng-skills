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
