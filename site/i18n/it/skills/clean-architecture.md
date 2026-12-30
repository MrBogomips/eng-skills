---
title: "Skill clean-architecture: architettura pulita"
description: "Rivede l'architettura applicativa (regola di dipendenza, SOLID) e tiene il codice nuovo lontano dagli anti-pattern del codice vicino."
source: "plugins/eng-skills/skills/clean-architecture/README.md"
sourceHash: "sha256:b29311c2695171d5dec94b1201748b6452d3d44e762ced2d9104578b6ea509eb"
---

Rivede l'architettura attorno a un dominio o a un codebase CRUD secondo regole a gravità fisse: regola di
dipendenza, porte e adattatori, livello applicativo, SOLID. Tiene anche i nuovi casi d'uso di un codebase
esistente lontano dagli anti-pattern del codice che hanno accanto, e ti dice quali ha incontrato.

## Perché

I modelli conoscono la clean architecture e SOLID, e sul semplice codice CRUD trovano da soli i problemi
SOLID. Gli sfuggono quelli del livello applicativo: nei test senza la skill, nessuna review ha segnalato codice
applicativo che dipende dai codici di errore del database né una decisione di dominio presa in un servizio
che interroga lo store, e ogni report aveva una forma e una scala di gravità diverse. Quando si chiedeva di
implementare una funzionalità accanto a handler che aprono le proprie transazioni, controllano i permessi
inline e fanno uno switch su un tipo, ogni esecuzione li copiava senza dire nulla. Con la skill, ogni review
ha trovato tutti e dodici i difetti inseriti apposta, con un'unica forma di report, e le esecuzioni di
implementazione hanno evitato gli anti-pattern e li hanno elencati uno per uno, con il miglioramento da fare.

## Casi d'uso

### Rivedere un repository

- **Contesto:** gli handler sono cresciuti, e una modifica in un punto ne rompe un altro.
- **Azione:** chiedi di rivedere l'architettura.
- **Risultato:** un report di un agente separato, con regole, gravità fisse, una nota di mentoring per ogni rilievo e
  i punti di forza da conservare.

### Aggiungere una funzionalità al codice esistente

- **Contesto:** un nuovo caso d'uso va accanto a handler che aprono le proprie transazioni.
- **Azione:** chiedi di implementarlo.
- **Risultato:** codice che non copia quei pattern, e una tabella di quelli incontrati, ciascuno con il miglioramento
  da fare.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
review the architecture of this repository and suggest how to improve it
implement the "renew a loan" use case described in docs/renewals.md
check the Lending module for layering and SOLID problems
```

Le review girano nell'agente `clean-architecture-reviewer`, indipendente da chi ha scritto il codice; sul codice
con un modello di dominio viene offerta anche la review di `ddd-reviewer`, e una review generale
dell'architettura le esegue entrambe.

## Configurazione

Il file delle impostazioni è `.eng-skills/clean-architecture.md`, o il percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto: stack, struttura, moduli, se il codice ha un modello di dominio e le forme che il progetto
ha scelto per pipeline, unit of work e porte. Le eccezioni stanno negli ADR, non qui. Quando manca, lo crea un design
o un'implementazione, che propone anche una riga per `AGENTS.md`: tiene la skill a portata di mano per il lavoro di
implementazione. Prima di una review la skill si limita a proporre di crearlo: se rifiuti, la review lavora su
valori dedotti e lo dice. Il file è committato con il progetto.

I valori sono le chiavi del suo front matter YAML. Un file di una versione precedente viene riscritto in questa
forma, con tutti i valori conservati, la prossima volta che la skill progetta o scrive.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/clean-architecture.md`, vedi [Configurazione](#configuration).
- **Report di review**: una tabella dei rilievi con gravità, ID della regola, `path:line` e correzione; una nota di
  mentoring per ogni rilievo (perché conta qui, il passo successivo); i punti di forza da conservare; i casi ammessi
  da un ADR accettato tramite `realizes`; le decisioni necessarie; ciò che è stato letto.
- **Implementazione**: il codice, e una tabella finale *House patterns met*: ogni anti-pattern incontrato, che cosa
  ha fatto invece il codice nuovo e il miglioramento suggerito per il codice esistente.
- **File di riferimento dei pattern**: uno per ogni pattern adottato, in `docs/patterns` se non indichi altro, con
  il suo `path:line` e il commit, scritto quando dici di sì.
  Il codice nuovo li segue; la skill avvisa quando un file citato è cambiato.
- **ADR**: decisioni ed eccezioni, scritte come proposte con la skill `adr`.

## Requisiti

Un modello di classe Sonnet o superiore.

## Limiti

- Non è per il modello di dominio in sé (aggregati, bounded context, eventi tra aggregati): per quello c'è
  `ddd-architect`.
- Non scrive ADR da sé (lo fa la skill `adr`), non va a caccia di bug e non rivede lo stile.
- I contratti dei pattern danno solo forme .NET; gli altri stack seguono i contratti.
- Quando il codebase non ha una pipeline o una unit of work, non ne costruisce una se non glielo chiedi: tiene
  pulito il codice nuovo dove può e segnala la mancanza.

## Skill correlate

- **Si affianca a**: [`ddd-architect`](/eng-skills/skills/ddd-architect/): a lei spettano le regole del modello di
  dominio; la sua review viene offerta sul codice che ne ha uno.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le decisioni e le eccezioni.
- **Si affianca a**: [`api-design`](/eng-skills/skills/api-design/),
  [`integration-design`](/eng-skills/skills/integration-design/),
  [`codebase-conventions`](/eng-skills/skills/codebase-conventions/),
  [`legacy-modernization`](/eng-skills/skills/legacy-modernization/) e
  [`test-strategy`](/eng-skills/skills/test-strategy/): lasciano a questa skill il livello applicativo e i suoi test
  di architettura.
- **Si affianca a**: [`access-control`](/eng-skills/sec-skills/skills/access-control/): lascia alla regola `CA-A2` di
  questa skill il punto in cui l'applicazione controlla un permesso.
- **Revisore**: [`clean-architecture-reviewer`](/eng-skills/agents/clean-architecture-reviewer/): rivede il codice,
  in sola lettura.
