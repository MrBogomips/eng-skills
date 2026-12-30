---
title: "Skill adr: registri delle decisioni"
description: "Scrive gli ADR nel template del progetto e tiene pulito il registro: archivio per le decisioni superate e un indice di una riga per ADR."
source: "plugins/eng-skills/skills/adr/README.md"
sourceHash: "sha256:6236fd8f8970ab43f28a6857ada769d836c5caf9758d70a7f60665e2e8e4f63e"
---

Scrive gli ADR (architecture decision record) nel template del progetto, o in una struttura fissa quando il progetto
non ne ha uno, e tiene pulito il registro: gli ADR non più in vigore vanno in un archivio, e uno script mantiene un
indice di una riga per ADR che un agente può leggere al posto di tutti gli ADR. Le review dell'intero registro vanno
all'agente [`adr-reviewer`](/eng-skills/agents/adr-reviewer/).

## Perché

Un registro di ADR si degrada in silenzio: lo stato lo decide chi scrive il file, le decisioni superate restano fra
quelle attive, gli indici non corrispondono più ai file, le sezioni di verifica citano test che nessuno ha scritto.
Chiunque legga dopo, persona o agente, carica così decisioni che non sono più in vigore. La skill fa sì che lo stato
resti una decisione delle persone, che il registro attivo si limiti a ciò che vale oggi e che le review siano
confrontabili, con gravità fisse e un'unica forma di report. Quando il progetto ha un suo template di ADR, dice anche
che cosa manca al template.

## Casi d'uso

### Registrare una decisione

- **Contesto:** il team sta scegliendo un event store, e le ragioni stanno solo in una discussione.
- **Azione:** chiedi un ADR.
- **Risultato:** un ADR proposto nel registro, la sua riga nell'indice, e ciò per cui il template del progetto non ha
  un posto.

### Sostituire una decisione

- **Contesto:** la decisione di un ADR accettato è cambiata.
- **Azione:** di' che cosa è cambiato, chi l'ha deciso e quando.
- **Risultato:** un ADR nuovo che nomina quello vecchio, quello vecchio in archivio con lo stato cambiato, e i link che
  vi puntavano riscritti. Senza il chi e il quando, l'ADR nuovo resta proposto e non si sposta niente.

## Come funziona

Uno stato è una decisione delle persone: la skill lo scrive solo quando dici chi l'ha presa e quando. Un ADR rifiutato,
superato o deprecato passa in archivio.

```mermaid
stateDiagram-v2
  accTitle: La vita di un ADR
  accDescr: Un ADR è scritto come proposto. Le persone lo accettano o lo rifiutano. Un ADR accettato lascia il registro quando un ADR accettato più recente lo supera, o quando è deprecato senza niente al suo posto.
  direction LR
  [*] --> proposed
  proposed --> accepted
  proposed --> rejected
  accepted --> superseded: uno più recente
  accepted --> deprecated: niente lo sostituisce
%% ink1: accepted
%% ink2: proposed
%% ink3: rejected superseded deprecated
```

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
write an ADR for using PostgreSQL as the event store instead of EventStoreDB
improve my draft ADR in docs/adr/0012-partner-auth.md
the decision in ADR 0007 changed: we move from Redis to an in-process cache
ADR 0004 is deprecated, nothing replaces it
set up an ADR register for this monorepo
review the ADR register in docs/adr
```

Un ADR nuovo è scritto come *proposto* finché non dici chi l'ha accettato e quando. Un ADR superato va in archivio
solo quando il suo successore è accettato.

## Configurazione

Il file delle impostazioni è `.eng-skills/adr.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del progetto.
La skill lo crea la prima volta che scrive un ADR o imposta un registro, a partire da ciò che il registro mostra:
cartelle, template, lingua, nomi dei campi, diciture degli stati, etichette dell'indice. Il resto lo chiede. Una review
non lo crea mai. Il file è committato con il progetto.

I valori sono le chiavi del suo front matter YAML. Un file di una versione precedente viene riscritto in questa forma,
con tutti i valori conservati, da `adr_index.py migrate` la prossima volta che la skill scrive.

## Ingressi e uscite

- **ADR**: nella cartella del registro, `docs/adr/` per impostazione predefinita, con nomi come quelli esistenti
  (`NNNN-title.md` in un registro nuovo). Gli ADR non più in vigore passano in `docs/adr/archive/`.
- **File delle impostazioni**: `.eng-skills/adr.md`, vedi [Configurazione](#configuration).
- **Indice**: un blocco che lo script genera in `docs/adr/README.md` per impostazione predefinita, una riga per ADR
  con la sua frase-regola. L'archivio ha il proprio e, in un monorepo, ogni area ha il suo `index-<area>.md`. Lo
  script lo esegue la skill stessa.
- **Setup del registro**: per un registro nuovo, che cosa copre (per impostazione predefinita il prodotto, non gli
  strumenti né le pratiche di lavoro, che vanno in `AGENTS.md`, nelle impostazioni o nelle skill del progetto), le
  aree di un monorepo e un rimando in `AGENTS.md` perché gli agenti leggano l'indice, proposti come diff.
- **Report di review**: una tabella fissa con gravità, criterio, `path:line` e correzione, una nota di mentoring per
  ogni rilievo, i punti di forza da conservare e ciò che la review ha letto.

## Requisiti

Python 3.9 o successivo per lo script dell'indice incluso (solo libreria standard). Un modello di classe Opus o
superiore.

## Limiti

- Non progetta la decisione: registra ciò che è stato deciso.
- Il template di ADR del progetto si segue così com'è; la skill segnala che cosa gli manca ma non lo cambia mai.
- Scrive le frasi-regola solo per gli ADR che tocca; il controllo dell'indice elenca gli ADR che ne sono ancora privi.

## Skill correlate

- **Prima di questa**: [`ddd-architect`](/eng-skills/skills/ddd-architect/), [`clean-architecture`](/eng-skills/skills/clean-architecture/)
  e [`api-design`](/eng-skills/skills/api-design/): chiudono un design o una review con le decisioni da registrare qui.
- **Prima di questa**: [`integration-design`](/eng-skills/skills/integration-design/),
  [`persistence-design`](/eng-skills/skills/persistence-design/), [`test-strategy`](/eng-skills/skills/test-strategy/),
  [`codebase-conventions`](/eng-skills/skills/codebase-conventions/) e [`domain-kb-write`](/eng-skills/skills/domain-kb-write/): propongono
  le scelte tecniche che incontrano.
- **Prima di questa**: [`environments`](/eng-skills/ops-skills/skills/environments/),
  [`observability`](/eng-skills/ops-skills/skills/observability/),
  [`resilience`](/eng-skills/ops-skills/skills/resilience/),
  [`release-rollout`](/eng-skills/ops-skills/skills/release-rollout/),
  [`performance-engineering`](/eng-skills/ops-skills/skills/performance-engineering/) e
  [`incident-readiness`](/eng-skills/ops-skills/skills/incident-readiness/): da
  `ops-skills`, propongono le loro scelte quando questa skill è installata.
- **Prima di questa**: [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/): da `ui-skills`, quando questa skill è
  installata propone le scelte da cui è difficile tornare indietro.
- **Revisore**: [`adr-reviewer`](/eng-skills/agents/adr-reviewer/): rivede l'intero registro, in sola lettura.
