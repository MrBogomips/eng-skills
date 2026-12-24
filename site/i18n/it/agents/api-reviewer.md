---
title: "Agente api-reviewer: review di API e messaggi"
description: "Subagente in sola lettura che rivede API HTTP e messaggi di un servizio rispetto ai contratti, o in modalità survey li descrive soltanto."
source: "plugins/eng-skills/agents/api-reviewer.md"
sourceHash: "sha256:8917f59a89eed25697bf234bdb2044fac1c3f24a3099e81350a56fed01ea1a75"
---

L'agente `api-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare per la review dell'API HTTP e dei messaggi di un servizio rispetto ai loro contratti, in sola lettura e in un contesto proprio: contratto non allineato al codice, modifiche che rompono i client, formato degli errori, paginazione, idempotenza. In modalità survey li descrive soltanto. Restituisce un report in una forma fissa, con ID delle regole, gravità fisse e path:line: va mostrato così com'è. Vanno forniti i percorsi o la base del diff, il file di tailoring di api-design se c'è, la cartella degli ADR e gli esiti dei controlli di api-design, non il giudizio di chi ha scritto. Non serve a progettare un'API (api-design) né alla review del livello applicativo (clean-architecture-reviewer).

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/api-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/api-reviewer.md).
