---
title: "Skill clean-architecture: architettura pulita"
description: "Rivede l'architettura applicativa (regola di dipendenza, SOLID) e orienta il nuovo codice lontano dagli anti-pattern della casa."
source: "skills/clean-architecture/README.md"
sourceHash: "sha256:5f2d921c9cce949eac1c03b374c1e6dd087a17366c848bad65bd4a183d5ea9b1"
---

Rivede l'architettura attorno a un dominio o a un codebase CRUD secondo regole a severità fisse: regola di
dipendenza, porte e adattatori, livello applicativo, SOLID. Orienta anche i nuovi casi d'uso di un codebase
esistente lontano dagli anti-pattern del codice che li circonda, e ti dice quali ha incontrato.

## Perché

I modelli conoscono la clean architecture e SOLID, e su semplice codice CRUD trovano da soli i problemi
SOLID. Mancano quelli del livello applicativo: nei test senza lo skill, nessuna review ha segnalato codice
applicativo che dipende dai codici di errore del database né una decisione di dominio presa in un servizio
che interroga lo store, e ogni report aveva forma e scala di severità diverse. Quando si chiedeva di
implementare una funzionalità accanto a handler che aprono le proprie transazioni, controllano i permessi
inline e fanno uno switch su un tipo, ogni esecuzione li copiava senza dire nulla. Con lo skill, ogni review
ha trovato tutti e dodici i difetti inseriti, in un'unica forma di report, e le esecuzioni di implementazione
hanno evitato gli anti-pattern elencando ciascuno con il miglioramento da fare.

## Uso

Chiedi con parole tue; Claude Code sceglie lo skill:

```text
rivedi l'architettura di questo repository e suggerisci come migliorarla
implementa il caso d'uso "rinnova un prestito" descritto in docs/renewals.md
controlla il modulo Lending per problemi di stratificazione e SOLID
```

Al primo uso crea il file di tailoring del progetto e propone una riga per l'`AGENTS.md` che tiene lo skill a
portata di mano per il lavoro di implementazione. Le review girano nell'agente `clean-architecture-reviewer`,
indipendente da chi ha scritto il codice; sul codice con un modello di dominio viene offerta anche la review
di `ddd-reviewer`, e una review generale dell'architettura le esegue entrambe.

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/clean-architecture.md`, o il percorso indicato dall'`AGENTS.md` /
  `CLAUDE.md` del progetto: stack, struttura, moduli, se il codice ha un modello di dominio e le forme che il
  progetto ha scelto per pipeline, unit of work e porte. Le deroghe stanno negli ADR, non qui.
- **Report di review**: una tabella dei rilievi con severità, ID della regola, `path:line` e correzione; una
  nota di mentoring per ogni rilievo (perché conta qui, il passo successivo); i punti di forza da mantenere; i
  casi che un ADR accettato del progetto ammette in deroga (elencati nel suo `realizes`; un ADR proposto non
  deroga nulla); le decisioni necessarie; ciò che è stato letto.
- **Implementazione**: il codice, e una tabella finale *House patterns met*: ogni anti-pattern incontrato, ciò
  che il nuovo codice ha fatto invece e il miglioramento suggerito per il codice esistente.
- **File di riferimento dei pattern**: un file Markdown per ogni pattern adottato in `docs/patterns` (la
  chiave `pattern_refs` del tailoring), con identificativo del pattern, regole, `path:line` e commit. Lo skill
  segue il riferimento nel codice nuovo, propone un file quando ne incontra uno buono e avvisa se il file citato
  è cambiato dopo quel commit.
- **ADR**: decisioni e deroghe, scritte come proposte con lo skill `adr`, con la regola derogata in `realizes`.

## Requisiti

Un modello di classe Sonnet o superiore.

## Limiti

- Non è per il modello di dominio in sé (aggregati, bounded context, eventi tra aggregati): per quello c'è
  `ddd-architect`.
- Non scrive ADR da sé (lo fa lo skill `adr`), non va a caccia di bug e non rivede lo stile.
- I contratti di pattern danno solo forme .NET; gli altri stack seguono i contratti.
- Quando il codebase non ha pipeline né unit of work, non ne costruisce una non richiesta: mantiene pulito il
  nuovo codice dove può e segnala la lacuna.
