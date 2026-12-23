# Persistence rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under *Waived by the
project*. A proposed decision waives nothing.

The *record* is the tailoring file, `.eng-skills/persistence-design.md`.

Severity: **high** data lost, wrong or read by the wrong customer, with nobody told; **medium** a later change or more
rows make it so, or stop the service; **low** costs time or clarity.

*Variants* names the tailoring key of `.eng-skills/persistence-design.md` (`—`: none). *Verified by*: the reviewer's
reading, with the criterion.

*Planned* is an entry with `state: planned`, a key named in the list `planned`, or the `planned` of a promise. It excuses
the difference between the record and the code (PER-K1), never a defect the code has today: that one is reported under
its rule, with what is planned.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| PER-D1 | high | What the project promises about the stored data stays true when two requests arrive together: a constraint, a lock or a version keeps it. | Promises on uniqueness, on a total or a limit, on a reference that must exist. With a domain model the version is the root's (DDD-T6). Not to a value that one request can check alone: PER-D2.  | `promises` | review: read, check, then write, with nothing that stops a second request in between; a promise of "one" with no unique constraint. |
| PER-D2 | medium | The database refuses the rows that the code would never write. | Tables written by the project: empty values, amounts and counts below their limit, a fixed set of words, references inside one module. A reference between modules with no foreign key: a question, unless the record says so. | `promises`, `mapping` | review: such a column with no constraint. One finding for each table. |
| PER-D3 | medium | The schema comes from migrations in the repository, run in order by one tool, and a versioned one that is on the base branch never changes. | Every relational schema the project owns. Running them at the start of the service (`Migrate()`, Flyway) holds the rule, and a repeatable migration (`R__`) may change. A document store: the scripts that change stored documents. | `migrations` | review: no migrations; a schema made from the mapping (`EnsureCreated`, `ddl-auto` with `create`, `create-drop` or `update`); such a migration edited on the branch. |
| PER-D4 | medium | Who approves a change of the schema, and who else reads or writes the tables, is on record. | Projects with a record. Without one it is a question, not a finding. | `approval`, `readers` | review: a missing value; another system that connects and is not in `readers`; a change to a table in `readers` that the entry does not speak of. Whether they should read it at all is INT-E7. |
| PER-D5 | medium | A query that a request makes on a table that grows is served by an index. | Filters, joins and foreign keys on tables that grow with use. Not to small tables of settings. | `growth` | review: no index narrows the query: none starts with one of its selective columns, the column is inside a function, or the index has a condition that the query has not. Not a column with few values, such as a status. Give the query's place. |
| PER-D6 | medium | A stored value keeps its meaning by itself: money without rounding and with its currency known, an instant with its zone, a month counted in a zone that is named. | Columns, and the queries that cut time in days, months or years. | `mapping` | review: money in floating point; a timestamp without zone for an instant; a month or a year taken in the zone of the session. |
| PER-O1 | medium | One way to reach the data, and any other has its place and its reason on record. | Projects that mix an ORM with SQL or with a second library. Read and write sides: DDD-T12. Without a record, a question. | `access`, `also` | review: a second way outside the places on record. |
| PER-O2 | medium | The number of queries, and of rows loaded, does not grow with the data when the answer does not. | Requests and jobs. Not to the children of one aggregate loaded to check its rule, nor to a set that a promise bounds, such as the appointments of one vet in one day. | — | review: a query inside a loop on rows; a table loaded whole to count or add it up; a list with no limit that grows with the table. |
| PER-O3 | medium | The mapping and the schema are compared before a release: at start, by a test on the same engine or, where migrations are made from the mapping, by a check in CI that none is pending. | Projects with an ORM. An in-memory database compares nothing. | `mapping_checked_by` | review: no such check. |
| PER-T1 | high | One customer's rows stay out of another's reach also when a query forgets the filter. | `tenancy.model` other than `single-tenant`, or a request that brings more customers. What keeps them apart: a policy in the database, a separate schema or database, a filter that the ORM puts in every query. | `tenancy.model`, `tenancy.kept_apart_by` | review: a filter written by hand in each query; a login that the policy does not bind: a superuser, one with `BYPASSRLS`, the owner of the tables without `FORCE ROW LEVEL SECURITY`; SQL that goes round the ORM's filter. |
| PER-T2 | high | Where no request says who the customer is, something else does. | Jobs, listeners, reports, other systems that connect, with more than one customer. | `tenancy.without_request` | review: such a reader that sees every customer, or none, with no word on record. |
| PER-T3 | medium | A row cannot point to another customer's row, and a test with two customers proves that they stay apart. | As PER-T1; the reference only with `shared-schema`. | `tenancy.proved_by` | review: with `shared-schema`, a reference by id alone between tables of the customers; no such test. |
| PER-R1 | medium | A report has a limit on how old its figures may be, and reads little enough that the live work does not feel it, with the figure on record. | Reports, exports, dashboards. Without a record the figure is a question. | `reports[].from`, `late`, `reads` | review: a request that adds up a table that grows, with no limit in time; an entry without the figure. |
| PER-R2 | high | A stored total can be made again from its source, and something compares the two. | Totals and counters kept beside the rows they come from, updated with them or later. Not to a value fixed on purpose, such as the amount of an invoice or the price at the time of the order. | `totals` | review: nothing rebuilds it, or nothing compares it. |
| PER-K1 | medium | The record and the code agree. | Projects with a record. | every key | review: a value not planned that the code contradicts, or a planned one that the code already has, when the defect falls under no other rule. |

With one customer today and more announced, the PER-T rules are read on the present code as what is still to do: one
finding under PER-T1 for all of them, and "more than one customer is announced" in its text.

A review of persistence cites only the rules of this catalog; the others are named to say where the method is: DDD in
`ddd-architect`. Messages and jobs that get lost or run twice are of `integration-design`, repositories and aggregates of
`ddd-architect`. Permissions, backups, prices and mail are not persistence: one sentence under *Outside this review*,
and no finding.
