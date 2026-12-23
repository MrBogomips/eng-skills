# Sheet music library

Lends sheet music to 300 choirs. `src/Scores.Api` (.NET) serves the website; `overdue` (Java) writes the reminders every
night. Both use one database: SQLite on the development machines, with the same schema as PostgreSQL in production.

## Numbers

12,000 titles, 40,000 loans, 2,500 members. The four librarians open the list of loans all day, one branch at a time;
the largest branch has 900 open loans. On Thursday evenings, before the rehearsals, about 60 members search at the same
time. The rest of the week there are two or three.

## Run it here

```sh
dotnet run --project src/Scores.Api -- seed     # fills scores.db
dotnet run --project src/Scores.Api             # http://localhost:5080
```

## Measurements

Every night the build server runs `perf/search.py` once against the version of the day and adds a line to
`perf/nightly.csv`. The build server also runs the backups and the builds of the other projects.
