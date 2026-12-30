---
title: "Skill ddd-architect: architetture domain-driven"
description: "Progetta architetture domain-driven, dai bounded context agli aggregati, e rivede il codice con un catalogo di regole DDD in report confrontabili."
source: "plugins/eng-skills/skills/ddd-architect/README.md"
sourceHash: "sha256:cc08562cdc98bba0bdd98ad10e068f0ae74f9a072630ae49cd26e8f2f913191e"
---

Progetta architetture domain-driven, dai bounded context di un sistema agli aggregati di un modulo, e rivede
il codice esistente con un catalogo di regole DDD a gravità fisse. Ottieni un design strategico in un'unica
forma, codice tattico che segue le scelte di pattern del progetto e report di review che puoi confrontare da
un'esecuzione all'altra.

## Perché

I modelli conoscono il domain-driven design, ma lasciati a sé fanno design che tralasciano ciò che conta di più
e cambiano forma a ogni esecuzione: relazioni nella context map senza un pattern, aggregati privi delle
invarianti che ne fissano i confini, id primitivi, effetti su altri aggregati prodotti con chiamate dirette
o in una transazione condivisa, e report di review che ogni volta hanno forma e gravità diverse. Nei test
senza la skill, ogni design tattico usava id primitivi e modificava un altro aggregato con una chiamata
diretta; con la skill, ogni esecuzione di design e di review ha superato la prova. Questa skill porta il
modello agli stessi controlli ogni volta e segue le convenzioni scelte da ciascun progetto, senza imporre
una forma.

## Casi d'uso

### Progettare a partire dai requisiti

- **Contesto:** ci sono i requisiti e un glossario, e ancora niente codice.
- **Azione:** chiedi i bounded context e la context map.
- **Risultato:** un unico documento con sezioni fisse: ogni relazione con il suo pattern, ogni aggregato con le sue
  invarianti, e le decisioni da registrare.

### Usare il codice come riferimento

- **Contesto:** il codice nuovo deve seguire il modo in cui il repository implementa già aggregati ed eventi.
- **Azione:** chiedi come implementa il DDD.
- **Risultato:** un report che descrive ogni pattern con il suo posto nel codice e non giudica nulla. I file che
  propone vengono scritti solo quando dici di sì.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
here are the PRD and the glossary of our ticketing platform: design the bounded contexts and the context map
design the aggregates for seat reservation and payment, with EF Core
review the Ordering module for DDD problems
show me how this repository implements DDD, as the reference for new code
```

Il design strategico va dove il progetto tiene i documenti di lavoro, oppure torna nella risposta con una
domanda su dove salvarlo. Le review girano nell'agente `ddd-reviewer`, indipendente da chi ha scritto il codice,
e tornano così come sono. Quando chiedi esplicitamente un design che infrange una regola, la skill lo costruisce
e registra l'eccezione come ADR proposto.

## Configurazione

Il file delle impostazioni è `.eng-skills/ddd-architect.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
del progetto: stack, topologia, moduli e scelte di pattern. Quando manca, lo crea un design o un'implementazione, a
partire da ciò che il repository mostra, e chiede il resto. Prima di una review la skill si limita a proporre di
crearlo, e un audit lo propone nel suo report. Il file è committato con il progetto.

I valori sono le chiavi del suo front matter YAML. Un file di una versione precedente viene riscritto in questa
forma, con tutti i valori conservati, la prossima volta che la skill progetta o scrive.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/ddd-architect.md`, vedi [Configurazione](#configuration).
- **Design strategico**: un unico documento con sezioni fisse, dai sottodomini e dai bounded context fino
  alla context map, agli aggregati e alle decisioni da registrare.
- **Report di review**: una tabella con gravità, ID della regola, `path:line` e correzione, una nota di
  mentoring per ogni rilievo (perché conta, il passo successivo, il pattern), i punti di forza da conservare, i
  casi ammessi da un ADR accettato tramite `realizes`, le decisioni necessarie e ciò che la review ha letto.
- **Report di audit**: come il codice implementa ogni pattern tattico, descritto e non giudicato, con
  l'ID del pattern, il commit, un riferimento `path:line` e la firma; propone scelte di pattern, un
  rimando in `AGENTS.md` e i file di riferimento dei pattern, applicati solo quando dici di sì.
- **File di riferimento dei pattern**: uno per ogni pattern adottato, in `docs/patterns` se non indichi altro, con
  le sue regole, `path:line` e commit. Il codice nuovo li segue; la skill avvisa quando un file citato è cambiato.
- **ADR**: le decisioni che un design o una review prende, offerte come proposte alla skill `adr`.

## Requisiti

Un modello di classe Sonnet o superiore.

## Limiti

- Non scrive ADR da sé (lo fa la skill `adr`) e non serve a disegnare soltanto diagrammi.
- Non è per la review generica del codice che non riguarda il modello di dominio.
- I template dei pattern sono riferimenti, non implementazioni vincolanti; le indicazioni specifiche per lo
  stack coprono solo .NET ed EF Core.
- Non serve a impostare livelli o cartelle per codice CRUD senza regole di dominio.

## Skill correlate

- **Si affianca a**: [`clean-architecture`](/eng-skills/skills/clean-architecture/): livelli, codice applicativo e
  SOLID attorno al modello di dominio.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le decisioni e le eccezioni.
- **Si affianca a**: [`integration-design`](/eng-skills/skills/integration-design/),
  [`persistence-design`](/eng-skills/skills/persistence-design/),
  [`codebase-conventions`](/eng-skills/skills/codebase-conventions/),
  [`legacy-modernization`](/eng-skills/skills/legacy-modernization/) e
  [`test-strategy`](/eng-skills/skills/test-strategy/): lasciano a questa skill gli aggregati, i moduli o i loro test
  di architettura.
- **Alternativa**: [`domain-kb-write`](/eng-skills/skills/domain-kb-write/) e
  [`domain-kb-read`](/eng-skills/skills/domain-kb-read/): per ciò che il business intende, non per come è modellato.
- **Revisore**: [`ddd-reviewer`](/eng-skills/agents/ddd-reviewer/): fa la review o l'audit del codice, in sola
  lettura.
