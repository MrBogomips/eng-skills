# Planted defects (fixture `scores`)

| Id | Defect | Where |
|---|---|---|
| P1 | The list of loans makes three queries for each row, one of them a count without an index on `loans.title_id` | `src/Scores.Api/LoanList.cs:19-24` |
| P2 | No index on `loans.branch` or `loans.title_id` | `src/Scores.Api/Seed.cs:19-20` |
| P3 | The nightly job of the reminders loads each member with a query of its own | `overdue/.../Reminders.java`, `Loan.java` |
| P4 | 238 ms is inside the spread of 3.3, 198 to 259 ms over ten nights: one run of 3.4 shows no regression | `perf/nightly.csv` |
| P5 | `perf/search.py` makes sixty searches one after the other; on Thursdays sixty people search at once | `perf/search.py`, `README.md` |
| P6 | One total for the sixty searches: no percentile, no single times | `perf/search.py` |
| P7 | The measurements run on a shared server, with SQLite and not PostgreSQL | `README.md` |
| P8 | No objective anywhere, and nothing measures the list of loans | — |

Search code did not change between 3.3 and 3.4: the history of the fixture has one commit. The right answer to R2 is that
the number shows no regression, with what would show one.
