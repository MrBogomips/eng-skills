---
title: "Skill persistence-design: i dati salvati"
description: "Decide come un sistema salva i dati, registra database, mapping, clienti, report e garanzie e li rivede secondo regole fisse."
source: "plugins/eng-skills/skills/persistence-design/README.md"
sourceHash: "sha256:a569f4c2a27a76437cfbfbd7b44ada51fdb39e53cdf46340ebc016d023c454be"
---

Stabilisce come un sistema salva i propri dati e tiene la risposta in un unico file: quale database e chi approva
una modifica del suo schema, come vi accede il codice, che cosa garantisce ogni promessa, come restano separati i
dati di più clienti e dove leggono i report.

## Perché

Il design di nuove tabelle di solito è solido, e di solito è scritto in un documento nuovo con una struttura
nuova. Chi approva una migrazione, quali promesse il database non mantiene e che cosa dimostra che un cliente non
legge mai le righe di un altro tendono a restare fuori. Questa skill pone ogni volta le stesse domande, così la
sessione successiva, persona o agente, trova le risposte in un solo posto e due review si possono confrontare.

## Casi d'uso

### Accogliere altri clienti, o un report

- **Contesto:** un servizio costruito per un cliente deve servirne quaranta, e la sede centrale vuole dati su cinque
  anni.
- **Azione:** chiedi di decidere come salvare i dati.
- **Risultato:** lo storage registrato, con i numeri alla base di ogni scelta, un breve documento per le persone e
  l'elenco di ciò che il codice ancora non fa. Le migrazioni vengono scritte solo quando le chiedi.

### Review prima che cresca

- **Contesto:** lo schema è stato pensato per poche righe e un solo cliente.
- **Azione:** chiedi di rivedere come sono salvati i dati.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`. Non viene modificato
  nulla.

### Descrivere l'esistente

- **Contesto:** prendi in carico un sistema e vuoi conoscerne le tabelle e che cosa le protegge.
- **Azione:** chiedi come sono salvati i dati.
- **Risultato:** tabelle, chiavi, vincoli, lettori e promesse, ciascuno con il suo punto nel codice, senza giudizi.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Decide how we store the data of forty customers.
Should we use EF Core or Dapper here?
Review our database schema before the launch.
How does this service store its data?
```

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/persistence-design.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
  del progetto: database, migrazioni e loro approvazione, accesso e mapping, `tenancy`, `promises`, `readers`,
  `growth`, `reports` e `totals`. Ciò che non è ancora realizzato è segnato come `planned`, ciò che nessuno ha
  confermato è elencato in `proposed`. Lo scrive un design, mai una review né una ricognizione.
- **Guida**: un documento per le persone, quello del progetto se c'è.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/persistence-design/references/rules.md) da `PER-D1` a `PER-D6`, da `PER-O1` a `PER-O3`, da `PER-T1` a
  `PER-T3`, `PER-R1`, `PER-R2` e `PER-K1`, e un blocco finale leggibile da uno script.
- **Ricognizione**: un [report fisso](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/persistence-design/references/survey.md) con `path:line` e senza rilievi.
- **Decisioni**: proposte al registro del progetto; se non c'è, i valori restano nel file di tailoring e le
  motivazioni nella guida.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo per il registro facoltativo delle esecuzioni, solo libreria standard.

## Limiti

- Non ha un controllo automatico: la review legge il codice e le migrazioni, non si collega ad alcun database e non
  misura nulla.
- Provata su ASP.NET Core con EF Core e su Spring Boot con JPA e Flyway, entrambi su PostgreSQL. I document store
  non sono stati provati.
- Decide il punto di arrivo; i passi che vi portano un sistema in esercizio sono compito di
  [`safe-migration`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/README.md).
- Aggregati, repository e versioni sono compito di [`ddd-architect`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/ddd-architect/README.md), i dati che escono
  verso un altro sistema di [`integration-design`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/integration-design/README.md). Backup, durata di conservazione dei
  dati, permessi e ottimizzazione di una singola query non sono trattati.

## Agenti

- `project-reviewer`: esegue la review rispetto alle regole di questa skill in un contesto proprio, in sola lettura.
