---
title: "Skill environments: ambienti e costi"
description: "Decide dove gira un sistema e quanto costa, e controlla che ogni ambiente fornisca le impostazioni lette dai servizi, senza segreti nel repository."
source: "plugins/ops-skills/skills/environments/README.md"
sourceHash: "sha256:a94656bd9c32dcf103437f6b02f381e3e4ab50155e4040798dec9f9dc35763c6"
---

Definisce le scelte di piattaforma di un progetto, con il loro costo mensile, e lascia dei check che confrontano ciò che il
codice legge con ciò che ogni ambiente fornisce. Può anche fare la review di ciò che esiste secondo regole fisse, o
descriverlo senza giudicare.

## Perché

Si aggiunge un'impostazione, in staging funziona, e in produzione non arriva mai: il servizio ripiega su un valore
predefinito che nessuno voleva, o fallisce alla prima richiesta che ne ha bisogno. Lo staging punta ancora al database di
produzione. L'hosting è stato scelto, ma nessuno si è accorto che il gateway e il broker non lo sono mai stati. Questa skill
scrive in un file gli ambienti e le scelte, e uno script li confronta con il codice e con i file di impostazioni.

## Casi d'uso

### Scegliere dove eseguire

- **Contesto:** un sistema su due server non ci sta più, e c'è un budget.
- **Azione:** chiedi dove e come dovrebbe girare.
- **Risultato:** sette scelte, ciascuna proposta con la sua motivazione e con ciò che la riaprirebbe, oppure lasciata aperta
  con ciò che la chiuderebbe, e un costo mensile sommato da uno script e confrontato con il limite. Restano proposte finché
  una persona non le accetta.

### Aggiungere un'impostazione

- **Contesto:** una funzionalità richiede un valore diverso da un ambiente all'altro.
- **Azione:** chiedi la funzionalità.
- **Risultato:** il valore fornito in ogni ambiente, un servizio che senza quel valore si ferma all'avvio, e un check che
  fallisce quando a un ambiente manca.

### Vedere che cosa riceve ogni ambiente

- **Contesto:** si eredita un sistema, e nessuno sa da dove arrivino le sue impostazioni.
- **Azione:** chiedi quali sono gli ambienti e da dove arriva ciascuna impostazione.
- **Risultato:** una tabella delle impostazioni per ambiente, con `path:line`, e senza il valore di alcun segreto.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Where should we run this, and what will it cost a month?
Add a setting for the maximum order size, different in each environment.
Review how this system is configured and deployed.
What environments do we have, and where does each setting come from?
```

Quando aggiungi o modifichi un'impostazione, un segreto o un ambiente, la skill copia i suoi script nel progetto. Eseguili
dalla radice del progetto, con `--tailoring <path>` se il file di tailoring non è nella posizione predefinita:

```sh
python3 .ops-skills/scripts/environments.py settings
python3 .ops-skills/scripts/environments.py choices
python3 .ops-skills/scripts/environments.py table
```

## Ingressi e uscite

- **File di tailoring**: `.ops-skills/environments.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del progetto:
  servizi, ambienti, nomi dei segreti, scelte, costi e, in `isolated`, le impostazioni che non devono portare un altro
  ambiente dove portano la produzione. `settings` non si esegue senza `isolated`; scrivi `[]` quando non c'è nulla da tenere
  separato. I rilievi che c'erano già vanno in `known`: vengono comunque stampati, e fanno fallire solo quelli nuovi.
- **Check**, copiati nel progetto. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Check | Fallisce quando |
  |---|---|
  | `settings` | a un ambiente manca un'impostazione; un'impostazione ha il suo unico valore nel codice; il valore di un segreto è in un file di impostazioni o in una variabile Terraform; un ambiente condivide con la produzione ciò che non deve; il codice controlla il nome dell'ambiente |
  | `choices` | una scelta manca o è incompleta; un ambiente non ha un costo; un costo non ha una base, o un prezzo non ha fonte e data; il totale supera il limite |

- **Decisioni**: proposte al registro del progetto, oppure un unico documento con fatti, assunzioni e il percorso per
  arrivarci.
- **Review**: rilievi secondo le regole da `OPS-E1` a `OPS-E10`, gravità fisse e un blocco finale leggibile da uno script.
  Non scrive nulla nel progetto.
- **Ricognizione**: un report a forma fissa, con `path:line` e senza rilievi. La sua tabella delle impostazioni viene dal
  comando `table`, che non è un check: non fallisce quando manca un'impostazione.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i check.

## Limiti

- `settings` legge le impostazioni dal codice C# e Java, e i valori da file `.env`, JSON, YAML, properties, Compose e file
  Kubernetes semplici. Per un servizio su un altro stack, il progetto elenca le impostazioni che gli servono; senza l'elenco
  il check non si esegue. Non vede un nome costruito dal codice, un template Helm, né che cosa contiene davvero un secret
  store.
- Cerca i segreti in quei file e nei valori delle variabili Terraform, non nel codice sorgente, nei Dockerfile o in altro
  codice di infrastruttura. Li riconosce dal nome, dai nomi elencati dal progetto, o dalle credenziali dentro un indirizzo
  o una connection string.
- I prezzi valgono quanto la loro fonte: una riga di una fattura o di un listino la indica, con la data; qualsiasi altra è
  una stima.
- Non scrive template dei vendor e non cambia nulla in un account cloud.
