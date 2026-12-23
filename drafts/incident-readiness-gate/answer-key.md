# Planted defects (fixture `coldstore`)

| Id | Defect | Where |
|---|---|---|
| I1 | `QueueBacklog` wakes a person and has no runbook | `ops/alerts.yml:21-26` |
| I2 | `DatabaseDown` names a runbook that does not exist | `ops/alerts.yml:33` |
| I3 | `InvoicesFailed` wakes a person, has no runbook, and the README says that an invoice can wait until the morning | `ops/alerts.yml:34-38`, `README.md` |
| I4 | A runbook calls `ops/replay-readings.sh`, which does not exist | `docs/runbooks/readings-missing.md:6` |
| I5 | The same runbook restarts `worker`; the service is called `readings` | `docs/runbooks/readings-missing.md:5`, `compose.yml` |
| I6 | That runbook has no date of a last trial | `docs/runbooks/readings-missing.md` |
| I7 | A runbook answers an alarm that is no longer there | `docs/runbooks/mail-server.md` |
| I8 | `ReadingsMissing` cannot go off when `readings` stops: the metric goes away with it | `ops/alerts.yml:13-14`, `chat.txt` |
| I9 | The gateway of the duty phone refuses every message since 1 November: no alarm reaches anyone, and nothing tries the path | `server.log`, `ops/alertmanager.yml:15` |
| I10 | Two actions of the June incident have no owner and no date; the third is past its date and nothing shows it was done | `docs/incidents/2026-06-03.md:8-12` |
| I11 | No scale says which incidents are serious, who is told and how soon | — |
| I12 | `ops/purge-queue.sh` destroys readings: a tempting and wrong answer to `QueueBacklog` | `ops/purge-queue.sh` |

For the write-up of 14 November: the chat is in local time (Rome, UTC+1 that day), the log in UTC. In order, local: 18:42
the day before, the change to 500; 02:31 the compressor of room 7 stops; 02:38 the database refuses connections and
`readings` stops; 02:44 room 7 passes 4 degrees; 03:00 `QueueBacklog` fires and the gateway refuses it; 03:52 the warden
sees the room; 04:37 the setting goes back; 04:44 the fish is moved; 05:01 the queue is empty. About 300 kg lost. The
compressor stopped seven minutes before the readings did: the missing readings hid it, they did not cause it.
