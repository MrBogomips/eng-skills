---
title: "Agente ddd-reviewer: review DDD e CQRS"
description: "Subagente in sola lettura che rivede un codebase secondo le regole DDD e CQRS, o in modalità audit ne descrive i pattern, con path:line."
source: "plugins/eng-skills/agents/ddd-reviewer.md"
sourceHash: "sha256:b93500b9c03c0b4617eacb7ff0852c39d9b33bf22c1cd6b7b3829ce8db2e444d"
---

L'agente `ddd-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Use to review a codebase or module against domain-driven design and CQRS rules, read-only, in its own context - children written outside their aggregate root, navigation or containment between aggregates, transactions spanning aggregates or modules, effects on other aggregates without domain events and an outbox, concurrency tokens off the root, repositories for non-roots, mutable value objects, public setters, primitive ids, read side hydrating aggregates, aggregates split across modules. Returns a report with rule IDs, fixed severities and path:line for every finding, in a fixed shape: show it to the user as it is. Give it the paths or modules, the project's ddd-architect tailoring file if any and the ADR folder, not the writer's own assessment. With mode audit it describes, without judging, how the code implements each tactical pattern, with path:line and signatures, as the project's reference. Not for designing a model or writing ADRs: the ddd-architect and adr skills do that.

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/ddd-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/ddd-reviewer.md).
