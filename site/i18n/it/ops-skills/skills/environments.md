---
title: "Skill environments: ambienti e costi"
description: "Definisce le scelte di piattaforma di un progetto e il loro costo mensile, e controlla che ogni ambiente dia ciò che il codice legge."
source: "plugins/ops-skills/skills/environments/README.md"
sourceHash: "sha256:62c16508e312bb15045598c41f533194d0360230c3d63dd58505ad8ed6b479bd"
---

Definisce le scelte di piattaforma di un progetto, con il loro costo mensile, e lascia dei controlli che confrontano ciò
che il codice legge con ciò che ogni ambiente fornisce. Può anche rivedere ciò che c'è secondo regole fisse, o
descriverlo senza giudicare.

## Perché

Si aggiunge un'impostazione, in staging funziona, e in produzione non arriva mai: il servizio ripiega su un valore
predefinito che nessuno voleva, o fallisce alla prima richiesta che ne ha bisogno. Lo staging punta ancora al database
di produzione. L'hosting è stato scelto, ma nessuno si è accorto che il gateway e il broker non lo sono mai stati.
Questa skill scrive in un file gli ambienti e le scelte, e uno script li confronta con il codice e con i file delle
impostazioni.

## Casi d'uso

### Scegliere dove far girare il sistema

- **Contesto:** un sistema su due server non ci sta più, e c'è un budget.
- **Azione:** chiedi dove e come dovrebbe girare.
- **Risultato:** sette scelte, ciascuna proposta con la sua motivazione e con ciò che la riaprirebbe, oppure lasciata
  aperta con ciò che la chiuderebbe, e un costo mensile sommato da uno script e confrontato con il limite. Restano
  proposte finché una persona non le accetta.

### Aggiungere un'impostazione

- **Contesto:** una funzionalità richiede un valore diverso da un ambiente all'altro.
- **Azione:** chiedi la funzionalità.
- **Risultato:** il valore fornito in ogni ambiente, un servizio che senza quel valore si ferma all'avvio, e un
  controllo che fallisce quando a un ambiente manca.

### Vedere che cosa riceve ogni ambiente

- **Contesto:** erediti un sistema, e nessuno sa da dove arrivano le sue impostazioni.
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

Quando aggiungi o modifichi un'impostazione, un segreto o un ambiente, la skill copia i suoi script nel progetto.
Eseguili dalla radice del progetto, con `--tailoring <path>` se il file delle impostazioni non è nella posizione
predefinita:

```sh
python3 .ops-skills/scripts/environments.py settings
python3 .ops-skills/scripts/environments.py choices
python3 .ops-skills/scripts/environments.py table
```

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/environments.md`, o del percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto. La skill crea il file quando definisce una scelta o un costo, quando cambia un'impostazione,
un segreto o un ambiente, o quando scrive codice di infrastruttura. Ci scrive ciò che il repository mostra e indica che
cosa devi confermare tu. Una review, un confronto o una descrizione non lo creano. Il file è committato con il progetto.

| Chiave | Che cosa imposta |
|---|---|
| `services` | ogni servizio, la sua cartella e il suo stack; `reads` elenca le impostazioni di uno stack che il controllo non legge |
| `environments` | ogni ambiente, i file e lo store che gli danno le impostazioni; `production: true` segna quello su cui stanno gli utenti |
| `secrets` | i nomi delle impostazioni che contengono segreti, mai i loro valori |
| `isolated` | le impostazioni che non devono portare un altro ambiente dove portano la produzione. Senza questa chiave `settings` non viene eseguito; scrivi `[]` quando non c'è nulla da tenere separato |
| `optional` | le impostazioni senza le quali un servizio funziona lo stesso |
| `known` | i rilievi che c'erano già: vengono stampati, ma solo quelli nuovi fanno fallire |
| `choices` | le sette scelte di piattaforma, ciascuna con la sua motivazione e con ciò che la riaprirebbe, oppure `open` |
| `costs` | la valuta, il limite mensile e una riga per ogni voce e ambiente |

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata sul percorso assoluto di una cartella, ogni esecuzione della
skill e dei suoi script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Ingressi e uscite

- **File delle impostazioni**: `.ops-skills/environments.md`, scritto dalla skill, vedi
  [Configurazione](#configuration).
- **Modifiche**: il codice che legge le impostazioni, i file che le forniscono, e codice di infrastruttura quando lo
  chiedi.
- **Script dei controlli**: `.ops-skills/scripts/environments.py` e `.ops-skills/scripts/settings_sources.py`, copiati
  dalla skill. In CI, quando il progetto ha `.ops-skills/delivery.md`, i nuovi job si dichiarano lì, tra i suoi `gates`.
- **Controlli**: exit 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Fallisce quando |
  |---|---|
  | `settings` | a un ambiente manca un'impostazione; un'impostazione ha il suo unico valore nel codice; il valore di un segreto è in un file delle impostazioni o in una variabile Terraform; un ambiente condivide con la produzione ciò che non deve; il codice controlla il nome dell'ambiente |
  | `choices` | una scelta manca o è incompleta; un ambiente non ha un costo; un costo non ha una base, o un prezzo non ha fonte e data; il totale supera il limite |

- **Decisioni**: proposte al registro del progetto. Se non c'è, un documento con i fatti, le assunzioni e la strada per
  arrivarci, dove il progetto tiene i suoi documenti, o in `.ops-skills/environments-plan.md` quando un posto così non
  c'è.
- **Review**: rilievi con le regole da `OPS-E1` a `OPS-E10`, gravità fisse e un blocco finale che uno script può
  leggere. Non scrive nulla nel progetto.
- **Ricognizione**: un report in forma fissa. La sua tabella delle impostazioni viene dal comando `table`, che non
  fallisce quando manca un'impostazione.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i controlli.

## Limiti

- `settings` legge le impostazioni dal codice C# e Java, e i valori da file `.env`, JSON, YAML, properties, Compose e
  file Kubernetes senza template. Per un servizio su un altro stack, il progetto elenca le impostazioni che gli servono;
  senza l'elenco il controllo non viene eseguito. Non vede un nome costruito dal codice, un template Helm, né che cosa
  contiene davvero uno store di segreti.
- Cerca i segreti in quei file e nei valori delle variabili Terraform, non nel codice sorgente, nei Dockerfile o in
  altro codice di infrastruttura. Li riconosce dal nome, dai nomi elencati dal progetto, o dalle credenziali dentro un
  indirizzo o una stringa di connessione.
- I prezzi valgono quanto la loro fonte: una riga presa da una fattura o da un listino la indica, con la data; ogni
  altra è una stima.
- Non scrive template dei vendor e non cambia nulla in un account cloud.

## Skill correlate

- **Si affianca a**: [`delivery`](/eng-skills/ops-skills/skills/delivery/): fa la build di ciò che gira in questi ambienti e lo promuove, e custodisce i segreti della pipeline stessa.
- **Si affianca a**: [`observability`](/eng-skills/ops-skills/skills/observability/): decide che cosa i servizi scrivono nei log e che cosa misurano.
- **Si affianca a**: [`resilience`](/eng-skills/ops-skills/skills/resilience/): decide che cosa succede quando una dipendenza si ferma, e come si copiano i dati.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le scelte come decisioni, quando `eng-skills` è installato.
- **Revisore**: [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede impostazioni, segreti e scelte di piattaforma, in sola lettura.
