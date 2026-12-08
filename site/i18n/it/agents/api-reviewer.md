---
title: "Agente api-reviewer: review di API e OpenAPI"
description: "Subagente in sola lettura che rivede l'API HTTP di un servizio e il suo contratto OpenAPI, o in modalità survey la descrive, con path:line."
source: "agents/api-reviewer.md"
sourceHash: "sha256:ee35c37aec2e81c38f7fe93cf315cbc1fe04d9297407622c6cc0494e70a4c2ee"
---

L'agente `api-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Use to review a service's HTTP API and its OpenAPI contract, read-only, in its own context - endpoints missing from the contract or hidden from its generator, statuses the code returns that the contract does not declare, a committed contract out of step with the code, breaking changes against the integration branch without a new version, error bodies outside the one format or with codes not in the contract, unbounded or inconsistent pagination, retried creations without an idempotency key, persistence entities exposed as payloads, hand-written copies of the API types. Also, with mode survey, describes without judging the operations the code exposes, their error formats and the contract's version. Returns a report in a fixed shape with rule IDs, fixed severities, path:line and a closing findings block: show it to the user as it is. Give it the paths or the diff base, the project's api-design tailoring file if any, the ADR folder and the outputs of the api-design checks, not the writer's own assessment. Not for designing an API or writing the contract (api-design), application-layer review (clean-architecture-reviewer) or ADRs (adr).

Le sue istruzioni complete sono in [`agents/api-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/agents/api-reviewer.md).
