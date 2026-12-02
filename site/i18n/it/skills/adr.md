---
title: "Skill adr: registri delle decisioni"
description: "Scrive gli ADR nel modello del progetto e tiene pulito il registro: archivio per le decisioni superate e un indice di una riga per ADR."
source: "skills/adr/README.md"
sourceHash: "sha256:094996f2cce1ae2933c037c1845f6e71fdda4e19b519bb67d5de9da5ec65323b"
---

Scrive gli ADR (architecture decision record) nel modello del progetto, o in una struttura fissa quando il
progetto non ne ha uno, e tiene pulito il registro: gli ADR non più in vigore vanno in un archivio, e uno
script mantiene un indice di una riga per ADR che un agente può leggere al posto di tutti gli ADR. Le review
dell'intero registro passano all'agente `adr-reviewer`.

## Perché

Un registro di ADR si degrada in silenzio: lo stato lo decide chi scrive il file, le decisioni superate
restano fra quelle attive, gli indici non corrispondono più ai file, le sezioni di verifica citano test che
nessuno ha scritto. Chiunque legga dopo, persona o agente, carica decisioni che non valgono più. Lo skill
lascia lo stato una decisione delle persone, limita il registro attivo a ciò che vale oggi e rende le review
confrontabili, con severità fisse e un'unica forma di report. Quando il progetto ha un suo modello di ADR,
dice anche che cosa gli manca.

## Uso

Chiedi con parole tue; Claude Code sceglie lo skill:

```text
write an ADR for using PostgreSQL as the event store instead of EventStoreDB
improve my draft ADR in docs/adr/0012-partner-auth.md
the decision in ADR 0007 changed: we move from Redis to an in-process cache
ADR 0004 is deprecated, nothing replaces it
review the ADR register in docs/adr
```

Un ADR nuovo nasce *proposto* finché non dici chi l'ha accettato e quando. Un ADR superato va in archivio
solo quando il suo successore è accettato.

## Ingressi e uscite

- **ADR**: nella cartella del registro, `docs/adr/` se il progetto non dice altro, con nomi come quelli
  esistenti (`NNNN-titolo.md` in un registro nuovo). Gli ADR non più in vigore vanno in `docs/adr/archive/`.
- **File di tailoring**: `.eng-skills/adr.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto, creato la prima volta che lo skill scrive un ADR, da ciò che il registro mostra: cartelle,
  modello, lingua, nomi dei campi, diciture degli stati, etichette dell'indice. Una review non lo crea mai.
- **Indice**: un blocco generato nel file indice del registro (`README.md` se non indicato altro), una riga
  per ADR con la sua frase-regola; l'archivio ha il proprio. Lo script lo lancia lo skill.
- **Report di review**: una tabella fissa con severità, criterio, `path:line` e correzione, una nota di
  mentoring per ogni rilievo, i punti di forza da conservare e ciò che la review ha letto.

## Requisiti

Python 3 per lo script dell'indice incluso (solo libreria standard). Un modello di classe Opus o superiore.

## Limiti

- Non progetta la decisione: registra ciò che è stato deciso.
- Il modello di ADR del progetto si segue così com'è; lo skill dice che cosa gli manca ma non lo cambia mai.
- Scrive le frasi-regola solo per gli ADR che tocca; il controllo dell'indice elenca quelli che ne sono
  ancora privi.
