---
title: "Agente adr-reviewer: review del registro ADR"
description: "Un subagente in sola lettura che rivede l'intero registro degli ADR e restituisce un report a forma fissa, con severità e path:line."
source: "plugins/eng-skills/agents/adr-reviewer.md"
sourceHash: "sha256:938b99de4ef71c890457c6b850b925e84e7223564161f60511d2ebccdbfcd006"
---

L'agente `adr-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Use to review an architecture decision record register as a whole, read-only, in its own context - ADRs contradicting each other, superseded ADRs still active or superseded by unaccepted ones, lineage on the wrong ADR, missing negative consequences, verification claims with no check behind them, index out of sync, broken links, decisions in force without an ADR. Returns a ranked report with fixed severities and path:line for every finding, in a fixed shape: show it to the user as it is, table included, so that reviews stay comparable. Give it the register path, the project's ADR tailoring file if any and the output of the adr skill's index check, not the writer's own assessment. Not for writing, superseding or improving a single ADR: the adr skill does that.

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/adr-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/adr-reviewer.md).
