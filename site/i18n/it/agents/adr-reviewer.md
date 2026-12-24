---
title: "Agente adr-reviewer: review del registro ADR"
description: "Un subagente in sola lettura che rivede l'intero registro degli ADR e restituisce un report a forma fissa, con gravità e path:line."
source: "plugins/eng-skills/agents/adr-reviewer.md"
sourceHash: "sha256:9213a416f9c44e9b7323d71ccb8d5862a6d7a9c34fd67b686a4e90877f83b73f"
---

L'agente `adr-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare per la review di un intero registro di ADR (architecture decision record), in sola lettura e in un contesto proprio: contraddizioni, ADR superati ancora attivi, discendenze sbagliate, conseguenze negative mancanti, controlli che non esistono, indice non allineato, link interrotti, decisioni senza ADR. Restituisce un report ordinato in una forma fissa, con gravità fisse e path:line: va mostrato così com'è, tabella compresa. Vanno forniti il percorso del registro, il file di tailoring degli ADR se c'è e l'esito del controllo dell'indice della skill adr, non il giudizio di chi ha scritto. Non serve a scrivere o migliorare un singolo ADR (adr).

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/adr-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/adr-reviewer.md).
