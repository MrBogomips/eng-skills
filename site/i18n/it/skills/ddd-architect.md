---
title: "Skill ddd-architect: architetture domain-driven"
description: "Progetta architetture domain-driven, dai bounded context agli aggregati, e rivede il codice con un catalogo di regole DDD in report confrontabili."
source: "plugins/eng-skills/skills/ddd-architect/README.md"
sourceHash: "sha256:053196299aef6d2d2bd2c95e676bdfdb630cc5fe021b6493912bbeae70e57dc7"
---

Progetta architetture domain-driven, dai bounded context di un sistema agli aggregati di un modulo, e rivede
il codice esistente con un catalogo di regole DDD a severità fisse. Ottieni un design strategico in un'unica
forma, codice tattico che segue le scelte di pattern del progetto e report di review confrontabili da
un'esecuzione all'altra.

## Perché

I modelli conoscono il domain-driven design, ma i design senza aiuto tralasciano ciò che conta di più e
cambiano forma a ogni esecuzione: relazioni nella context map senza un pattern, aggregati privi delle
invarianti che ne fissano i confini, id primitivi, effetti su altri aggregati prodotti con chiamate dirette
o in una transazione condivisa, e report di review che ogni volta hanno forma e severità diverse. Nei test
senza lo skill, ogni design tattico usava id primitivi e modificava un altro aggregato con una chiamata
diretta; con lo skill, ogni esecuzione di design e di review ha superato i controlli. Lo skill porta il
modello agli stessi controlli ogni volta e segue le convenzioni scelte da ciascun progetto, senza imporre
una forma.

## Uso

Chiedi con parole tue; Claude Code sceglie lo skill:

```text
here are the PRD and the glossary of our ticketing platform: design the bounded contexts and the context map
design the aggregates for seat reservation and payment, with EF Core
review the Ordering module for DDD problems
show me how this repository implements DDD, as the reference for new code
```

Al primo uso può chiederti ciò che il repository non mostra. Il design strategico va dove il progetto tiene
i documenti di lavoro, oppure torna nella risposta con una domanda su dove salvarlo. Le review girano
nell'agente `ddd-reviewer`, indipendente da chi ha scritto il codice, e tornano così come sono. Quando
chiedi esplicitamente un design che infrange una regola, lo skill lo costruisce e registra la deroga come
ADR proposto.

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/ddd-architect.md`, o il percorso indicato dall'`AGENTS.md` /
  `CLAUDE.md` del progetto, creato al primo uso da ciò che il repository mostra: stack, topologia, moduli e
  scelte di pattern. Prima di una review senza tailoring, lo skill propone di crearlo.
  I valori sono le chiavi del suo front matter YAML; un file di una versione precedente viene riscritto in questa
  forma, con tutti i valori, la prossima volta che lo skill scrive.
- **Design strategico**: un unico documento con sezioni fisse, dai sottodomini e dai bounded context fino
  alla context map, agli aggregati e alle decisioni da registrare.
- **Report di review**: una tabella con severità, ID della regola, `path:line` e correzione, una nota di
  mentoring per ogni rilievo (perché conta, il passo successivo, il pattern), i punti di forza da conservare, i
  casi che un ADR accettato ammette in deroga con `realizes`, le decisioni necessarie e ciò che la review ha letto.
- **Report di audit**: come il codice realizza ogni pattern tattico, descritto e non giudicato, con
  l'identificativo del pattern, il commit, un riferimento `path:line` e la firma; propone scelte di pattern, un
  rimando in `AGENTS.md` e i file di riferimento dei pattern, applicati solo con il tuo sì.
- **File di riferimento dei pattern**: uno per ogni pattern adottato in `docs/patterns`, con regole,
  `path:line` e commit. Il codice nuovo li segue; lo skill avvisa se un file citato è cambiato.
- **ADR**: le decisioni che un design o una review prende, offerte come proposte allo skill `adr`.

## Requisiti

Un modello di classe Sonnet o superiore.

## Limiti

- Non scrive ADR da sé (lo fa lo skill `adr`) e non serve a disegnare solo diagrammi.
- Non è per la code review generica che non riguarda il modello di dominio.
- I modelli di pattern sono riferimenti, non implementazioni vincolanti; le indicazioni specifiche per lo
  stack coprono solo .NET ed EF Core.
- Non serve a impostare livelli o cartelle per codice CRUD senza regole di dominio.
