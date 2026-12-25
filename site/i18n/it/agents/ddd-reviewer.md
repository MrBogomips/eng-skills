---
title: "Agente ddd-reviewer: review DDD e CQRS"
description: "Subagente in sola lettura che rivede un codebase secondo le regole DDD e CQRS, o in modalità audit ne descrive i pattern, con path:line."
source: "plugins/eng-skills/agents/ddd-reviewer.md"
sourceHash: "sha256:fea187f0398abf260d0f448b52dd3770f30dbc9894153aaec55620547291ef1c"
---

L'agente `ddd-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare per la review di una codebase o di un modulo rispetto alle regole di domain-driven design e CQRS, in sola lettura e in un contesto proprio: confini degli aggregati, transazioni, eventi di dominio, incapsulamento, repository, lato lettura. In modalità audit descrive, senza giudicare, come il codice realizza ogni pattern tattico. Restituisce un report in una forma fissa, con ID delle regole, gravità fisse e path:line: va mostrato così com'è. Vanno forniti i percorsi o i moduli, il file di tailoring di ddd-architect se c'è e la cartella degli ADR, non il giudizio di chi ha scritto. Non serve a progettare un modello (ddd-architect) né a scrivere ADR (adr).

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/ddd-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/ddd-reviewer.md).
