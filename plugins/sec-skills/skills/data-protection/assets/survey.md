# Personal data survey

- Commit: <sha, and "uncommitted changes" when there are some>
- Date: <YYYY-MM-DD>
- Tailoring: <path or "none"> · Census: <path or "none">

## Not covered

- whether the project complies with any law, and whether each field, time or receiver is right
- backups, what other services do with the data, and settings kept outside the repository
- <what else was not read>

## Coverage

- Read in full: <paths> · Sampled: <paths> · Not read: <paths and reason>

## Stored

| # | Field | Class | What it holds | Whose | Where |
|---|---|---|---|---|---|
| 1 | <Entity.Field> | <class of the census, "not in the census", or "no census"> | <in a few words; "copy of ..." for a copy> | <the person it is about> | `<path:line>` |

## Where it goes

| # | Destination | Fields | How | Where |
|---|---|---|---|---|
| 1 | <log, reply of an operation, service, export> | <fields, or "whole Entity"> | <the call, and "nothing in the code calls it" when so> | `<path:line>` |

## How long it stays

| # | Data | What a document says | What the code does |
|---|---|---|---|
| 1 | <entity or fields> | <time, `path:line`, or "nothing"> | <time, what starts it, `path:line`, or "nothing deletes it"> |

## Protection and traces

| # | Fields | Encrypted or hashed by the code | Trace of access |
|---|---|---|---|
| 1 | <fields> | <how, `path:line`, or "no"> | <how, `path:line`, or "no"> |

```yaml
survey: {commit: "<sha>", personal_fields: <n>, destinations: <n>}
```
