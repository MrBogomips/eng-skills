---
title: "Agente security-design-reviewer: review"
description: "Un subagente in sola lettura che rivede un progetto secondo le regole di sicurezza adottate, con un report a forma fissa, gravità fisse e path:line."
source: "plugins/sec-skills/agents/security-design-reviewer.md"
sourceHash: "sha256:dc4e6cdd7ccd26e4f8dbf0def6b24d58d2ae363e03bc2f9a4a2bd24bcf613cb9"
---

L'agente `security-design-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare per la review di un progetto rispetto alle regole di sicurezza che ha adottato, in sola lettura e in un contesto proprio: operazioni senza un permesso o senza un test di rifiuto, token non convalidati del tutto, dati personali scritti nei log, inviati per intero o conservati troppo a lungo, un threat model che il codice ha superato, invarianti violate, testo esterno che decide che cosa fa un agente. Restituisce un report in una forma fissa, con identificativi delle regole, gravità fisse e path:line: va mostrato così com'è. Vanno forniti la skill, il commit, l'ambito, il tailoring, la cartella delle decisioni e gli esiti dei controlli, non il giudizio dell'autore. Non è una scansione delle vulnerabilità.

Le sue istruzioni complete sono in [`plugins/sec-skills/agents/security-design-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/agents/security-design-reviewer.md).
