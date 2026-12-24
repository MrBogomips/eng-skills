---
title: "Agente delivery-reviewer: review di un ambito"
description: "Un subagente in sola lettura che rivede un ambito del repository secondo le sue regole, con un report a gravità fisse e path:line."
source: "plugins/ops-skills/agents/delivery-reviewer.md"
sourceHash: "sha256:1c9cccd7a2d2a3dfcb0f66dd89de0ef53d30e2a74765a8ecbaf7d88680622e4e"
---

L'agente `delivery-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Fa la review, in sola lettura e in un contesto proprio, di un ambito del repository rispetto alle regole di quell'ambito: delivery (CI/CD), observability, environments, resilience (guasti, backup), release-rollout (passi, ritorno indietro, flag), incident-readiness (runbook, reperibilità, azioni) o performance-engineering (obiettivi). Da usare prima di un merge o di un rilascio. Restituisce un report con gravità fisse e path:line: va mostrato così com'è. Vanno forniti l'ambito, la radice del repository, il file di tailoring, la cartella delle decisioni e il riferimento di base, non il giudizio dell'autore. Non serve a progettare, correggere o diagnosticare un'esecuzione fallita.

Le sue istruzioni complete sono in [`plugins/ops-skills/agents/delivery-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/agents/delivery-reviewer.md).
