---
title: "Agente simplicity-reviewer: review del design"
description: "Subagente in sola lettura che mette alla prova design, specifiche e piani prima della realizzazione, in cerca di ciò che si può tagliare."
source: "plugins/eng-skills/agents/simplicity-reviewer.md"
sourceHash: "sha256:5c604cca415f8cd6f335bfb33c3ecea5c87be3bf8bd92c0432502b57847e0360"
---

L'agente `simplicity-reviewer` non ha ancora una pagina propria. Ecco come si descrive, e quando Claude Code lo usa:

> Da usare per mettere in discussione un design, una specifica, un piano o una struttura di file prima che venga realizzata, in sola lettura e in un contesto proprio: parti che nessun requisito richiede, parti più grandi del loro carico, informazioni tenute in due posti, preparazioni lunghe, file troppo grandi o con nomi poco chiari per gli agenti che li leggono, e requisiti che nulla soddisfa. Restituisce un report in una forma fissa, con ID delle regole, path:line e una tabella che mostra dove ogni requisito è soddisfatto dopo i tagli: va mostrato così com'è. Vanno forniti il design, i requisiti e il tailoring di design-simplifier se c'è, non il giudizio dell'autore. Non serve per il codice (semplificazione o review).

Le sue istruzioni complete sono in [`plugins/eng-skills/agents/simplicity-reviewer.md`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/agents/simplicity-reviewer.md).
