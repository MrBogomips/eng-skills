---
title: "Skill adr: registri delle decisioni"
description: "Scrive gli ADR nel modello del progetto e tiene pulito il registro: archivio per le decisioni superate e un indice di una riga per ADR."
source: "plugins/eng-skills/skills/adr/README.md"
sourceHash: "sha256:a50ba0ed93f30a4c1cf2d94c9fafecfb2e358638fe650683b8926f883c3c11be"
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
set up an ADR register for this monorepo
review the ADR register in docs/adr
```

Un ADR nuovo nasce *proposto* finché non dici chi l'ha accettato e quando. Un ADR superato va in archivio
solo quando il suo successore è accettato.

## Ingressi e uscite

- **ADR**: nella cartella del registro, `docs/adr/` se il progetto non dice altro, con nomi come quelli
  esistenti (`NNNN-titolo.md` in un registro nuovo). Gli ADR non più in vigore vanno in `docs/adr/archive/`.
- **File di tailoring**: `.eng-skills/adr.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto, creato la prima volta che lo skill scrive un ADR, da ciò che il registro mostra: cartelle,
  modello, lingua, nomi dei campi, diciture degli stati, etichette dell'indice. Una review non lo crea mai. I
  valori sono le chiavi del suo front matter YAML; un file di una versione precedente viene riscritto in questa
  forma, con tutti i valori, da `adr_index.py migrate` la prossima volta che lo skill scrive.
- **Indice**: un blocco generato nel file indice del registro (`README.md` se non indicato altro), una riga
  per ADR con la sua frase-regola; l'archivio ha il proprio e, in un monorepo, ogni area ha il suo
  `index-<area>.md`. Lo script lo lancia lo skill.
- **Impianto del registro**: per un registro nuovo, che cosa copre (il prodotto, se non si decide altro; non
  gli strumenti né le pratiche di lavoro, che vanno in `AGENTS.md`, nelle impostazioni o negli skill del
  progetto), le aree di un monorepo e un rimando in `AGENTS.md` perché gli agenti leggano l'indice, proposti
  come diff.
- **Report di review**: una tabella fissa con severità, criterio, `path:line` e correzione, una nota di
  mentoring per ogni rilievo, i punti di forza da conservare e ciò che la review ha letto.

## Requisiti

Python 3 per lo script dell'indice incluso (solo libreria standard). Un modello di classe Opus o superiore.

## Limiti

- Non progetta la decisione: registra ciò che è stato deciso.
- Il modello di ADR del progetto si segue così com'è; lo skill dice che cosa gli manca ma non lo cambia mai.
- Scrive le frasi-regola solo per gli ADR che tocca; il controllo dell'indice elenca quelli che ne sono
  ancora privi.
