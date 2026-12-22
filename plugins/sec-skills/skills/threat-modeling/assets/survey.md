# Outside data survey

- Commit: <sha, and "uncommitted changes" when there are some>
- Date: <YYYY-MM-DD>
- Tailoring: <path or "none"> · Threat model: <path or "none">

## Not covered

- whether what the service does with outside data is safe, and which threats follow from it
- gateways, networks, providers and settings outside the repository, and the running system
- <what else was not read>

## Coverage

- Read in full: <paths> · Sampled: <paths> · Not read: <paths and reason>

## What comes in

| # | Way in | What it brings | Who can write it | What the code verifies | Where |
|---|---|---|---|---|---|
| 1 | <request, webhook, queue, feed, reply of a service or of a language model, page an agent opens> | <fields or text> | <who, as far as the code shows> | <the check and what it proves, or "nothing"> | `<path:line>` |

## What is done with it

| # | Way in | Goes to | Effect | Where |
|---|---|---|---|---|
| 1 | <number of the row above> | <store, reply, log, language model, other service> | <what changes or leaves> | `<path:line>` |

## What an agent can do

| # | Action | Arguments the language model chooses | What the code checks on them | Where |
|---|---|---|---|---|
| 1 | <tool> | <arguments> | <the check, or "nothing"; a limit written only in the prompt is quoted as such> | `<path:line>` |

```yaml
survey: {commit: "<sha>", ways_in: <n>, agent_actions: <n>}
```
