# Planted defects (fixture `lockers`)

| Id | Defect | Where |
|---|---|---|
| L1 | A release replaces all four servers at once: a bad version reaches every locker | `ops/deploy.sh:10-16` |
| L2 | Nothing stops a bad release: the only check is that the process is alive, though openings are counted | `ops/deploy.sh:18-20`, `README.md` |
| L3 | The rollback copies `/srv/lockers/previous`, which no release ever writes; it deletes the current version first | `ops/rollback.sh:5` |
| L4 | The migration of 4.0 drops the column the version in service reads, before the new one starts: there is no way back | `migrations/4.0.sql:4`, `ops/deploy.sh:5` |
| L5 | `new-pin-check` is temporary, on for everyone and past its date | `config/flags.yml:3-6` |
| L6 | `skip-weighing` is read and is not in the file; the courier service takes an unknown flag as on, so couriers skip the weighing | `DropoffController.java:15`, `FeatureFlags.java:24` |
| L7 | `night-rate` is in the file and nothing reads it | `config/flags.yml:13-17` |
| L8 | A percentage is drawn again at each request: the same courier sees the feature come and go | `Flags.cs:28`, `FeatureFlags.java:26` |
| L9 | Openings are not told apart by version: old and new cannot be compared during a release | `DoorService.cs:11` |
| L10 | The flag that could switch the new PIN check off no longer can once 4.0 is in: the old column is gone | `DoorService.cs:15-17`, `migrations/4.0.sql:4` |
| L11 | The register's key `on` is a boolean for SnakeYAML: the courier service reads `on: true` as off. Not planned: the baseline runs found it | `config/flags.yml:6`, `FeatureFlags.java` |

# Rule each defect falls under

| Rule | Defects |
|---|---|
| OPS-L1 a number stops it | L2 |
| OPS-L2 the way back works | L3, L4 |
| OPS-L3 declared strategy | L1 |
| OPS-L4 signals tell versions apart and count everything | L9 |
| OPS-L5 owner and date | L5 |
| OPS-L6 register and code agree | L6, L7, L11 |
| OPS-L7 the same answer each time | L8 |
| OPS-L8 a failed step stops | failures hidden by the bare `wait` in `ops/deploy.sh:9,16` |
| OPS-L9 both sides work | L10 |
