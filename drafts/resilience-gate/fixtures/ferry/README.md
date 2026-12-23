# Ferry bookings

Sells tickets for the ferries of four islands. `src/Bookings.Api` (.NET) serves the website; `manifest` (Java) sends the
list of passengers of each crossing to the port authority, which must have it 30 minutes before departure.

## What it depends on

- **Payment provider**: charges the card. The contract promises 99.5% a month. A charge accepts an `Idempotency-Key`
  header: a repeated key returns the first result, for 24 hours.
- **Tide service** of the harbour office: heights for the next seven days, published once a day at 05:00. The website
  shows them beside each crossing.
- **Port authority**: receives the passenger list. Its system is closed on Sundays from 02:00 to 06:00.
- PostgreSQL 16 and RabbitMQ 3, on our own server with everything else.

## Numbers

About 1,500 bookings on a day in August, 60 in January; at most 25 a minute. Two of us look after the system, in office
hours. A captain can sail with a printed list.

If something serious happens we can lose one hour of bookings at most, and we have to sell again within four hours.
The accountant needs the bookings for ten years. Passengers upload a photo of their identity document for the crossings
that need one: the files are in `/srv/ferry/documents`.

## Operations

- `ops/backup.sh` runs every night at 03:00 from cron. We have never had to use a backup.
- `ops/deploy.sh` applies the new files in `migrations/` and restarts the services.
- The ships send their position every ten seconds, about 300,000 rows a day in August. The website shows the last one.
  The disk is at 78%.
