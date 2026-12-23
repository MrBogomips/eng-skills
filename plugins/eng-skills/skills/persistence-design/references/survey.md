# Survey of the storage

The survey describes, with evidence, and judges nothing: no findings, no severities, no "gap", "should" or "missing", no
word on what could go wrong. Every reference is `path:line`, one for each row of each table.

Look for: connection settings and logins; migrations, SQL scripts, `EnsureCreated`, `ddl-auto`; `DbContext`,
`OnModelCreating` and conventions, `@Entity` and its annotations, repositories and queries in code; SQL in strings;
views, triggers, policies; columns that name a customer; what the documents say of others who connect.

Fixed sections, in this order, headings and column names in English, the content in the tailoring's `language` or,
without one, in the language of the request. A section with nothing to show says "none found" and what was searched.

```markdown
# Storage survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Database and settings

| What | Value | Where |
|---|---|---|

{Engine and version, who creates the schema, migrations, logins, isolation level, mapping check: the value, or "not set".}

## Tables

| Table | Key | Columns | References | Constraints and indexes | Module | Where |
|---|---|---|---|---|---|---|

{Say "by convention of {library}" for what no line states.}

## Reads and writes

| Where | Table | Reads or writes | Through | Filter, or what it loads |
|---|---|---|---|---|

## What keeps the project's promises

| Promise | Said at | Kept by | Where |
|---|---|---|---|

{"Kept by": the constraint, lock or version, or "a check in the code".}

## Customers

{How the data of more than one customer is told apart, or "one customer".}

## Reports and other readers

| Who | Reads | How | Where |
|---|---|---|---|

## Coverage

Read in full: … · Sampled: … · Not read: …
```
