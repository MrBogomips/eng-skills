---
title: "Installa e configura eng-skills"
description: "Come installare il plugin eng-skills e configurarlo per un progetto, secondo quanto descritto nel README del repository."
source: "plugins/eng-skills/README.md"
sourceHash: "sha256:719d5153c6a04b353d8a467830178dd8ac17e76c9e01457ca4fadf4b5d598892"
---

## Installazione

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Installa il plugin per intero: `adr` affida le review del registro all'agente `adr-reviewer`, `ddd-architect`
affida le review a `ddd-reviewer` e le decisioni a `adr`, `clean-architecture` affida le review a
`clean-architecture-reviewer` e offre `ddd-reviewer` sul codice con un modello di dominio, e gli agenti di
documentazione si appoggiano a `technical-writing`. Per provare il plugin da un checkout, vedi
[Development](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/README.md#development).

## Avvio rapido

```text
write an ADR for the decision to use PostgreSQL as our event store
```

Ottieni un ADR proposto nel registro del progetto (`docs/adr/`, a meno che il progetto tenga gli ADR
altrove), la sua riga nell'indice del registro e `.eng-skills/adr.md`, che registra le convenzioni del
registro. Se il repository non le mostra, lo skill te le chiede prima.

## Requisiti

Python 3 per gli script inclusi (solo libreria standard).

## Configurazione

`adr`, `api-design`, `cicd-pipelines`, `ddd-architect` e `clean-architecture` tengono le loro impostazioni in
`.eng-skills/<skill>.md` nella radice del progetto, creato quando lo skill progetta o scrive per la prima volta, mai
da una review. Le impostazioni sono le chiavi del front matter YAML del file; un file di una versione precedente,
con le impostazioni nel corpo, viene riscritto in questa forma la prossima volta che lo skill scrive, con tutti i
valori; una review si limita a proporlo. `technical-writing` e `docs-impact` leggono una sezione facoltativa `## Documentation` nel `CLAUDE.md` o
`AGENTS.md` del progetto: per le chiavi vedi i loro README.

Quando la variabile d'ambiente `HARNESS_TRACE_DIR` indica una cartella con percorso assoluto, gli script inclusi
aggiungono una riga per esecuzione a `eng-skills.jsonl` in quella cartella: lo skill, lo script, l'ora di inizio, la
durata e l'esito, nulla del progetto. Senza la variabile non scrivono nulla.

Questa pagina riporta le sezioni di installazione e configurazione del [README](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/README.md) del plugin.
