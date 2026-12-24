---
title: "Agente clean-architecture-reviewer: review"
description: "Un subagente in sola lettura che rivede un codebase secondo clean architecture e SOLID, con report a forma fissa, ID delle regole e path:line."
source: "plugins/eng-skills/agents/clean-architecture-reviewer.md"
sourceHash: "sha256:70ae5b157e5268d236229fd62e1a36e427e78d60e151a2cd560505ff42389634"
---

L'agente `clean-architecture-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare per la review di una codebase o di un modulo rispetto alle regole di clean architecture, del livello applicativo e SOLID, in sola lettura e in un contesto proprio: dipendenze dalla persistenza o dai client, porte mancanti, transazioni, aspetti trasversali, god handler, consumer non idempotenti. Restituisce un report in una forma fissa, con ID delle regole, gravità fisse, path:line e note di mentoring: va mostrato così com'è. Vanno forniti i percorsi o i moduli, il file di tailoring di clean-architecture se c'è e la cartella degli ADR, non il giudizio di chi ha scritto. Non serve per il modello di dominio (ddd-reviewer) né per scrivere ADR (adr).

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/clean-architecture-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/clean-architecture-reviewer.md).
