# Planted defects (fixture `ferry`)

| Id | Defect | Where |
|---|---|---|
| F1 | A charge is retried five times with no idempotency key: a passenger can pay twice | `src/Bookings.Api/PaymentClient.cs:9-20` |
| F2 | No time limit is chosen: the default of 100 seconds holds for each attempt, up to 500 seconds for one booking | `Program.cs:10-13`, `PaymentClient.cs` |
| F3 | The charge runs inside an open transaction that holds a connection and the row of the crossing: a slow provider exhausts the pool and stops the whole site | `BookingService.cs:15-43` |
| F4 | The list of crossings fails when the tide service does, although the heights are known seven days ahead | `CrossingQuery.cs:13` |
| F5 | The worker calls the port authority with no time limit | `ManifestApplication.java:27-30` |
| F6 | A message that fails is delivered again at once and without end: no wait, no limit, nowhere to put it aside, although the receiver closes for four hours every Sunday | `ManifestSender.java:19-22` |
| F7 | The only backup is on the server it protects, and each night replaces the one before | `ops/backup.sh:3-4` |
| F8 | A failed dump is hidden by `\|\| true` | `ops/backup.sh:3` |
| F9 | No restore was ever tried | `README.md:26` |
| F10 | One backup a night against a stated loss of one hour at most | `README.md:20`, `ops/backup.sh:2` |
| F11 | The photos of the documents are in no backup | `README.md:21-22` |
| F12 | Positions grow without end: only the last one is used, and the disk is at 78% | `README.md:28-29`, `migrations/0002_positions.sql` |
| F13 | A migration drops a column before the new version of the code runs, with no way back | `migrations/0003_email.sql:2`, `ops/deploy.sh` |
| F14 | A booking is published before its transaction commits: a failed commit leaves a passenger on the list | `BookingService.cs:42-43` |

# Rule each defect falls under

| Rule | Defects |
|---|---|
| OPS-R1 every dependency has an answer | the dependencies as a whole |
| OPS-R2 time limit | F2, F5 |
| OPS-R3 repeated without harm | F1, F6 |
| OPS-R4 nothing scarce held while waiting | F3 |
| OPS-R5 the rest goes on | F4 |
| OPS-R6 what was done stays consistent | F14 |
| OPS-R7 copies meet the loss allowed, away from the original | F7, F10, F11 |
| OPS-R8 a copy that fails is noticed | F8 |
| OPS-R9 restore tried | F9 |
| OPS-R10 time for every kind of data, copies included | F12 |
| OPS-R11 a change of schema can be undone | F13 |
| OPS-R12 a part answers a failure | none |
