---
title: "Agente clean-architecture-reviewer: review"
description: "Un subagente in sola lettura che rivede un codebase secondo clean architecture e SOLID, con report a forma fissa, ID delle regole e path:line."
source: "plugins/eng-skills/agents/clean-architecture-reviewer.md"
sourceHash: "sha256:67c966551e695fc66dfb7acaa576ebaa78a67fd5f7c0a06e8264a8650c56bcaa"
---

L'agente `clean-architecture-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Use to review a codebase or module against clean architecture, application-layer and SOLID rules, read-only, in its own context - domain or application code depending on persistence, database error codes or concrete clients, external systems without ports, handlers owning transactions, cross-cutting concerns inline instead of in the pipeline, commands returning views, domain decisions in services that query the store, non-idempotent consumers, duplicated switches on a type, god handlers, mechanisms declared and never used. Returns a report with rule IDs, fixed severities, path:line, mentoring notes, strengths and coverage, in a fixed shape: show it to the user as it is. Give it the paths or modules, the project's clean-architecture tailoring file if any and the ADR folder, not the writer's own assessment. Not for the domain model (ddd-reviewer) or for writing ADRs (adr).

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/clean-architecture-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/clean-architecture-reviewer.md).
