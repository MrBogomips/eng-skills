---
title: "Installa e configura eng-skills"
description: "Come installare il plugin eng-skills e configurarlo per un progetto, secondo quanto descritto nel README del repository."
source: "plugins/eng-skills/README.md"
sourceHash: "sha256:4b403faa46473de24e5c4fa71bdd96328988c46a58ed913d09d89d8ae87d6252"
---

## Installazione

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Installa il plugin per intero: `adr` affida le review del registro all'agente `adr-reviewer`, `ddd-architect`
affida le review a `ddd-reviewer` e le decisioni a `adr`, `clean-architecture` affida le review a
`clean-architecture-reviewer` e offre `ddd-reviewer` sul codice con un modello di dominio, `test-strategy` affida le
review a `test-reviewer`, `design-simplifier` a `simplicity-reviewer`, `integration-design`, `persistence-design`,
`safe-migration`, `codebase-conventions` e `legacy-modernization` a `project-reviewer`, e gli agenti di documentazione
si appoggiano a `technical-writing`. Per provare il plugin da un checkout, vedi
[Development](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/README.md#development).

## Avvio rapido

```text
write an ADR for the decision to use PostgreSQL as our event store
```

Ottieni un ADR proposto nel registro del progetto (`docs/adr/`, a meno che il progetto tenga gli ADR
altrove), la sua riga nell'indice del registro e `.eng-skills/adr.md`, che registra le convenzioni del
registro. Se il repository non le mostra, la skill te le chiede prima.

## Requisiti

Python 3 per gli script inclusi (solo libreria standard).

## Configurazione

`adr`, `api-design`, `cicd-pipelines`, `ddd-architect`, `clean-architecture`, `integration-design`,
`persistence-design`, `safe-migration`, `codebase-conventions`, `legacy-modernization`, `test-strategy` e
`domain-kb-write` tengono le loro impostazioni in `.eng-skills/<skill>.md` nella radice del progetto, creato quando la skill progetta o scrive per la
prima volta, mai da una review. `design-simplifier` legge un file dello stesso tipo, scritto solo quando chiedi di
conservare le impostazioni. `domain-kb-read` legge il file di `domain-kb-write`. Le impostazioni sono le chiavi del
front matter YAML del file; un file di una versione precedente, con le impostazioni nel corpo, viene riscritto in
questa forma la prossima volta che la skill scrive, con tutti i valori; una review si limita a proporlo.
`technical-writing` e `docs-impact` hanno un file dello stesso tipo: i valori della sezione `## Documentation`, che
leggevano fino alla 0.14, vengono copiati nel file la prima volta che scrivono. Rimuovi la sezione quando entrambi i
file esistono, oppure non appena `technical-writing` ha il proprio, se nessuna riga della sezione serve a
`docs-impact`.

Quando la variabile d'ambiente `HARNESS_TRACE_DIR` indica una cartella con percorso assoluto, gli script inclusi
aggiungono una riga per esecuzione a `eng-skills.jsonl` in quella cartella: la skill, lo script, l'ora di inizio, la
durata e l'esito, nulla del progetto. Ogni skill che nelle sue istruzioni ha una riga su `record_run.py` registra
anche la propria esecuzione, con la modalità, se ne prevede, al posto dello script: tutte tranne `ddd-architect`,
`clean-architecture`, `design-simplifier`, `domain-kb-write` e `domain-kb-read`. Senza la variabile non viene scritto
nulla.

Questa pagina riporta le sezioni di installazione e configurazione del [README](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/README.md) del plugin.
