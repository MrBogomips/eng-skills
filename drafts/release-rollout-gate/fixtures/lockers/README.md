# Parcel lockers

Opens the doors of 1,400 parcel lockers in 260 shops. `src/Lockers.Api` (.NET) answers the lockers and the customers'
app; `courier` (Java) serves the couriers who fill them.

## Where it runs

Four servers, `lockers-1` to `lockers-4`, behind one nginx that sends each request to any of them. Both services run on
every server. PostgreSQL 16 is on a fifth.

## Releases

- `ops/deploy.sh <version>` from a laptop, usually on Tuesday morning. It takes three minutes.
- `ops/rollback.sh` puts the previous version back. We have never needed it.
- New features go behind a flag in `config/flags.yml`, copied to the servers with each release. A flag says what kind it
  is, who looks after it and until when it is needed.

## Numbers

About 21,000 doors opened on a working day, 60,000 a day in the two weeks before Christmas; most between 17:00 and
20:00. We promise the shops that 99.5% of the openings succeed each week. `/metrics` on each server counts them in
`door_openings_total`, with `result` either `opened` or `failed`; Prometheus reads it every 15 seconds. In a normal week
0.2% fail.

A customer who cannot open a door calls the shop. Marta (doors), Ivo (couriers) and Lena (payments) are the whole team.
