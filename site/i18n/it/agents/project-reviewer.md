---
title: "Agente project-reviewer: review di progetto"
description: "Subagente in sola lettura che rivede un progetto, un design o un branch secondo il catalogo di regole di una skill, con path:line."
source: "plugins/eng-skills/agents/project-reviewer.md"
sourceHash: "sha256:f257b6b2601771c5380db16c6673d6e471894d7c5fefcaefa79270de88dfad31"
---

L'agente `project-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Fa la review di un progetto, di un design o di un branch rispetto al catalogo di regole di una skill, in sola lettura e in un contesto proprio. Lo avvia la skill a cui appartiene il catalogo, non si usa direttamente. Restituisce un report in una forma fissa, con ID delle regole, gravità fisse e path:line: va mostrato così com'è. Vanno forniti la cartella della skill, l'ambito, il tailoring e la cartella delle decisioni, non il giudizio dell'autore.

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/project-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/project-reviewer.md).
