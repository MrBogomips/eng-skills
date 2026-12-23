# Domain architecture: {system}

{YYYY-MM-DD} · Sources: {PRD, glossary, other inputs read} · Status: proposal

## 1. Subdomains

Domain vision statement: {two or three sentences: what the core does that competitors do not, and why it is
worth the investment}

| Subdomain | Type | Approach | Reason |
|---|---|---|---|
| {name} | {core / supporting / generic} | {DDD / transaction script / CRUD} | {why this type and this approach, from the sources} |

## 2. Bounded contexts

| Context | Subdomains | Responsibility | Terms it owns |
|---|---|---|---|
| {name} | {…} | {one sentence} | {terms, with the meaning they have here} |

Terms with more than one meaning, and the name each context gives them:

| Term in the sources | Context: name and meaning |
|---|---|
| {term} | {Context A: name, meaning; Context B: name, meaning} |

## 3. Context map

| Upstream | Downstream | Pattern | What crosses (events, API, data) |
|---|---|---|---|
| {context} | {context} | {customer/supplier, conformist, anticorruption layer, open host service, published language, partnership, shared kernel, separate ways} | {…} |

{Optional diagram of the same relationships.}

## 4. Aggregates

### {Context}: {Aggregate}

- Invariants: {one per line, each a rule the aggregate enforces in every transaction}
- References by id: {other aggregates}
- Events raised: {events, and who reacts}

## 5. Deployment and integration

{Deployment units and why; how contexts integrate (events with an outbox, APIs); which context boundaries a
unit crosses.}

## 6. Decisions to record

| # | Decision | Options weighed | ADR |
|---|---|---|---|
| 1 | {one prescriptive sentence} | {…} | {to write / existing ID} |

## 7. Open questions

1. {Question}: {what changes with each answer}
