# Survey of the exchanges

The survey describes, with evidence, and judges nothing: no findings, no severities, no "gap", "should" or "missing", no
word on what could go wrong. Every reference is `path:line`.

Look for: HTTP clients and endpoints others call; publishers, listeners and their settings; hosted services, timers,
`@Scheduled`, Quartz, Hangfire, cron entries, scheduled workflows; files read or written for others; connections to a
second database; in-process events (`ApplicationEventPublisher`, Spring Modulith's event store, MediatR notifications).

Fixed sections, in this order, headings and column names in English, the content in the tailoring's `language` or,
without one, in the language of the request. A section with nothing to show says "none found" and what was searched.

```markdown
# Integration survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Exchanges

| From | To | How | Carries | Sent at | Received at | Before, in or after the transaction | Repeat | Order |
|---|---|---|---|---|---|---|---|---|

{"Received at" is "not in this repository" when it is not. "Repeat" and "Order": what the code does, or "nothing in the
code".}

## Jobs

| Job | Where | When | Finds its work by | Marks it done by |
|---|---|---|---|---|

## Transactions that change more than one thing

| Where | What changes together |
|---|---|

## Broker and settings

| Setting | Value | Where |
|---|---|---|

{Exchanges, queues, confirms, persistence, acknowledgement, retry, dead letters: the value in the code, or "not set".}

## Coverage

Read in full: … · Sampled: … · Not read: …
```
