---
title: "Agente test-reviewer: review dei test"
description: "Subagente che rivede i test di una modifica o di un progetto secondo la strategia dichiarata, con report a forma fissa e path:line."
source: "plugins/eng-skills/agents/test-reviewer.md"
sourceHash: "sha256:b131508a790af674eb48ef743e22c9ee3ba7ef1f704b44453a487fa8e7eb4eb0"
---

L'agente `test-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare per la review dei test di una modifica o di un progetto rispetto alla strategia che il progetto dichiara, in un contesto proprio: test che non possono fallire, doppi nel posto sbagliato, un sostituto al posto del database reale, stato condiviso, limiti e comportamenti senza test, test saltati oltre la loro data. Compila ed esegue il codice su una copia, a meno che non gli si chieda di giudicare con la sola lettura. Restituisce un report in una forma fissa, con ID delle regole e path:line: va mostrato così com'è. Vanno forniti l'ambito, il tailoring, la guida ai test e l'esito del controllo, non il giudizio dell'autore. Non serve a scrivere test (test-strategy).

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/test-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/test-reviewer.md).
