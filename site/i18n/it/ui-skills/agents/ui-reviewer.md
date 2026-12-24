---
title: "Agente ui-reviewer: review del frontend"
description: "Subagente in sola lettura che rivede una pull request di un frontend e cerca ciò che i controlli non vedono: duplicati, stati mancanti, asserzioni vuote."
source: "plugins/ui-skills/agents/ui-reviewer.md"
sourceHash: "sha256:5c2ac047797cfe3e54a38666b0521cb98769c5ea4a291579dc4cd136d054b931"
---

L'agente `ui-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare su una pull request di un progetto frontend che aggiunge o modifica componenti del kit, schermate o le loro matrici degli stati, oppure i livelli dei controlli e il loro workflow di CI, per una review in sola lettura di ciò che i controlli non possono vedere: componenti di dominio che quasi duplicano altri componenti o il kit, viste che conoscono i dati, matrici degli stati incomplete rispetto al design o agli errori dell'API, asserzioni nelle story che non verificano nulla. Vanno forniti la base del diff, i percorsi modificati e il design o il contratto dell'API se c'è, non il giudizio di chi ha scritto. Restituisce un report in una forma fissa: va mostrato all'utente così com'è.

Le sue istruzioni complete sono in [`plugins/ui-skills/agents/ui-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/agents/ui-reviewer.md).
