---
title: "Agente clean-architecture-reviewer: review"
description: "Un subagente in sola lettura che rivede un codebase secondo clean architecture e SOLID, con report a forma fissa, ID delle regole e path:line."
source: "agents/clean-architecture-reviewer.md"
sourceHash: "sha256:a4f0a096b768d9a14952fd6defcd8feca0516cea0d3cb327f7144aa568d73e7d"
---

L'agente `clean-architecture-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Use to review a codebase or module against clean architecture, application-layer and SOLID rules, read-only, in its own context - domain or application code depending on persistence, database error codes or concrete clients, external systems without ports, handlers owning transactions, cross-cutting concerns inline instead of in the pipeline, commands returning views, domain decisions in services that query the store, non-idempotent consumers, duplicated switches on a type, god handlers, mechanisms declared and never used. Returns a report with rule IDs, fixed severities, path:line, mentoring notes, strengths and coverage, in a fixed shape: show it to the user as it is. Give it the paths or modules, the project's clean-architecture tailoring file if any and the ADR folder, not the writer's own assessment. Not for the domain model (ddd-reviewer) or for writing ADRs (adr).

Le sue istruzioni complete sono in [`agents/clean-architecture-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/agents/clean-architecture-reviewer.md).
