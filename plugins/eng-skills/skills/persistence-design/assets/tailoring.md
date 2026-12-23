---
# Every value below is an example: replace it, or take its key away, then this line. Keep the other comments.
database: relational                 # relational | document | mixed
engine: PostgreSQL 16                # with its version
migrations:
  tool: Flyway
  path: src/main/resources/db/migration
  run_by: the pipeline, with a login of its own
approval: the lead of the clinic team, on every pull request that adds a migration    # who, and on what
access: full-orm                     # full-orm | micro-orm | raw-sql: how the code reads and writes
also: the yearly figures, in SQL, because they group three tables    # a second way, where and why; or none
mapping: names in snake_case; ids made by the code; money in whole cents; instants with their zone
mapping_checked_by: the service when it starts, `ddl-auto` set to validate    # or a test on the same engine, or a check in CI; or nothing
tenancy:
  model: shared-schema               # single-tenant | shared-schema | schema-per-tenant | database-per-tenant
  # With single-tenant the other keys go.
  customer: practice_id, on every table but `breed`
  kept_apart_by: row level security, which binds the login of the service because it does not own the tables; the practice is set in each transaction
  without_request: the notices job takes one practice at a time; an event carries the practice
  proved_by: PracticeIsolationTest, two practices, every repository
  state: planned                     # built | planned
# What the project says is always true of the stored data, and what keeps it when two requests arrive together.
promises:
  - id: one-appointment
    promise: a vet has one appointment at a time
    kept_by: nothing                 # today: a constraint, a lock or a version, by name; or nothing
    planned: exclusion constraint `appointment_no_overlap`    # take it away when there is nothing to change
# Tables that somebody else reads or writes, with their own login.
readers:
  - id: vets-app
    table: appointment
    who: the phone app of the vets
    login: vet_app
    released: twice a year
growth:
  - id: appointments
    table: appointment
    now: 90000
    later: 1800000 in five years
    from: 20 practices as busy as the first
reports:
  - id: yearly-figures
    from: live-system                # live-system | read-replica | data-warehouse
    late: none                       # how old the figures may be
    reads: 90,000 rows, once a month
    state: built
# Totals and counters stored beside the rows they come from.
totals:
  - id: visits-by-month
    table: visit_month
    updated_by: a trigger on `visit`, in the same transaction
    rebuilt_by: the function `rebuild_visit_month`
    compared_by: a job, every night
    state: planned                   # planned: the whole entry is the target
guide: docs/data.md                  # the document for people: tables and reasons
adr_dir: docs/adr                    # decisions; take it away when there is none
planned: []                          # keys with no state of their own, such as migrations, whose value is not built yet
proposed: [approval, appointments]   # keys, or ids of entries, whose value nobody confirmed yet
language: en                         # of the guide, the reviews and the surveys
---

# Tailoring: persistence-design

How this system stores its data. Read and written by the `persistence-design` skill, read by the `project-reviewer`
agent. Nothing below the front matter is read by a script.

## Notes

What the keys cannot say. A waiver of a rule is a decision, not a note.
