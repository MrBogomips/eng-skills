---
title: "Agente ddd-reviewer: review DDD e CQRS"
description: "Un subagente in sola lettura che rivede un codebase o un modulo secondo le regole DDD e CQRS, con un report a forma fissa, ID delle regole e path:line."
source: "agents/ddd-reviewer.md"
sourceHash: "sha256:5fd572df477da88e9ea16c7033265902e4c567f2b1741a6f74ad2ddd3fb68d82"
---

L'agente `ddd-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Use to review a codebase or module against domain-driven design and CQRS rules, read-only, in its own context - children written outside their aggregate root, navigation or containment between aggregates, transactions spanning aggregates or modules, effects on other aggregates without domain events and an outbox, concurrency tokens off the root, repositories for non-roots, mutable value objects, public setters, primitive ids, read side hydrating aggregates, aggregates split across modules. Returns a report with rule IDs, fixed severities and path:line for every finding, in a fixed shape: show it to the user as it is. Give it the paths or modules, the project's ddd-architect tailoring file if any and the ADR folder, not the writer's own assessment. Not for designing a model or writing ADRs: the ddd-architect and adr skills do that.

Le sue istruzioni complete sono in [`agents/ddd-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/agents/ddd-reviewer.md).
