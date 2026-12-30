---
title: "Skill observability: log, metriche e SLO"
description: "Imposta log, correlazione, metriche e obiettivi di servizio per uno o più servizi, e lascia dei controlli che li mantengono veri."
source: "plugins/ops-skills/skills/observability/README.md"
sourceHash: "sha256:7b8c1b260fbe56a03a60a4bb204289a0a16813b7f1c328c9cf7280db3d4fb82f"
---

Imposta log, correlazione, metriche e obiettivi di servizio per uno o più servizi, e lascia dei controlli che li
mantengono veri. Può anche rivedere ciò che c'è secondo regole fisse, o descriverlo senza giudicare.

## Perché

Il problema raramente è la prima configurazione. Un mese dopo un servizio scrive `traceId` e l'altro `Scopes[].TraceId`,
un nuovo worker perde l'identificativo, un numero di telefono diventa l'etichetta di una metrica, e un allarme tiene
d'occhio una metrica che nessuno esporta. Questa skill scrive le scelte in un file e le controlla: i nomi dei campi e
dove ciascun servizio li scrive, i flussi da seguire da un capo all'altro, i campi che non escono mai dall'applicazione
e la riga di codice da cui viene ciascun indicatore attivo. Che la metrica sia davvero esportata lo verifica la review.

## Casi d'uso

### Seguire una richiesta

- **Contesto:** un ordine arriva al servizio di magazzino con un altro identificativo, e il supporto non riesce a
  collegare i due.
- **Azione:** chiedi di rendere un ordine tracciabile da un servizio all'altro.
- **Risultato:** un solo identificativo nei log di entrambi, e un test che fallisce quando una modifica lo perde.

### Preparare un rilascio

- **Contesto:** i servizi vanno in produzione a breve, e nessuno ha guardato che cosa scrivono nei log.
- **Azione:** chiedi una review di logging e monitoraggio.
- **Risultato:** rilievi con gravità fisse e `path:line`, prima i dati personali e i segreti.

### Definire gli obiettivi

- **Contesto:** l'unico target è una frase, «disponibile al 99,9%».
- **Azione:** chiedi obiettivi di servizio e allarmi.
- **Risultato:** eventi buoni su eventi validi, una finestra, un error budget con la sua policy, e soglie di allarme
  calcolate da uno script.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We can't follow an order from the shop API to the warehouse service in the logs.
Review the logging and monitoring of these services before we go live.
We need SLOs and sensible alerts for this API.
What do these services log, and what do we measure today?
```

I controlli che lascia nel progetto si eseguono dalla sua radice:

```sh
python3 .ops-skills/scripts/observability.py source
python3 .ops-skills/scripts/observability.py trail --logs artifacts/logs
python3 .ops-skills/scripts/observability.py objectives
```

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/observability.md`, o del percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto. La skill crea il file quando imposta o cambia log, tracing o metriche, o quando definisce gli
obiettivi. Ci scrive ciò che il repository mostra, chiede il resto una volta sola, e lascia fuori ciò che nessuno sa. Il
file è committato con il progetto.

| Chiave | Che cosa imposta |
|---|---|
| `log_format`, `telemetry`, `telemetry_stack`, `telemetry_products` | come i servizi scrivono i log e che cosa riceve la telemetria; le regole di allarme si scrivono solo per un prodotto nominato qui |
| `correlation` | come viaggia l'identificativo: header W3C o un header tuo |
| `fields`, `levels`, `production_level` | il contratto dei log: i nomi che ogni riga porta, i livelli ammessi e il più basso in produzione |
| `services` | ogni servizio, la sua cartella e il suo stack, e dove scrive ciascun campo |
| `flows` | che cosa si deve poter seguire da un capo all'altro, passo per passo |
| `sensitive`, `redactors`, `canaries` | i campi che non arrivano mai alla telemetria, le funzioni che li mascherano, e i valori inventati che il test cerca. Senza `sensitive`, `log-source` non viene eseguito |
| `trace_sampling_percent`, `log_retention_days` | la quota di tracce e i giorni di log che si conservano |
| `objectives_file`, `pattern_refs` | dove stanno gli obiettivi e i riferimenti al codice, di solito in `docs/slo.md` e `docs/patterns` |

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata sul percorso assoluto di una cartella, ogni esecuzione della
skill e del suo script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Ingressi e uscite

- **File delle impostazioni**: `.ops-skills/observability.md`, scritto dalla skill, vedi
  [Configurazione](#configuration). Una review non scrive nulla nel progetto; una ricognizione può proporre il file, e
  lo scrive solo se sei d'accordo.
- **Modifiche**: il codice che scrive i log e misura, e un test che esegue un flusso e salva i log.
- **Script dei controlli**: `.ops-skills/scripts/observability.py`, copiato dalla skill. Alla CI vanno solo i controlli
  che hanno già qualcosa da leggere; quando il progetto ha `.ops-skills/delivery.md`, i nuovi job si dichiarano lì, tra
  i suoi `gates`.
- **Controlli**: exit 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Comando | Fallisce quando |
  |---|---|---|
  | `log-source` | `source` | un campo sensibile arriva in un log, nell'etichetta di una metrica o in uno span; un valore viene composto dentro un messaggio |
  | `log-trail` | `trail` | un flusso perde il suo identificativo; una riga viola il contratto; un valore di test trapela |
  | `objectives` | `objectives` | a un obiettivo manca una parte; un indicatore attivo non indica alcuna riga di codice; un allarme non può mai scattare |

- **File degli obiettivi**: quello indicato da `objectives_file`, `docs/slo.md` nel template, scritto dalla skill.
- **Review**: rilievi con le regole da `OPS-O1` a `OPS-O10`, gravità fisse e un blocco finale che uno script può
  leggere.
- **Ricognizione**: un report in forma fissa, con `path:line`.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i controlli.
- Per `log-trail`, log strutturati, un oggetto JSON per riga, e un test del progetto che esegue il flusso e salva
  l'output di ciascun servizio come `<service>.log`.

## Limiti

- `log-source` legge C# e Java. Un servizio in un altro linguaggio viene indicato come non letto; `log-trail` e
  `objectives` funzionano con qualsiasi linguaggio.
- `log-source` riconosce i campi sensibili dal nome. Non vede un valore sotto un altro nome, un oggetto intero passato
  al log, né ciò che scrive nei log un framework. `log-trail` li intercetta solo quando nei log raccolti compare un
  valore di test dichiarato o il nome di un campo sensibile.
- Scrive regole di allarme solo per un prodotto che il progetto ha nominato e solo per gli indicatori attivi; per gli
  altri, le soglie che `objectives` stampa sono la specifica. Non dice mai che un target proposto è stato misurato.
- Non scrive runbook, non esegue test di carico e non cerca la causa di un singolo incidente.

## Skill correlate

- **Si affianca a**: [`incident-readiness`](/eng-skills/ops-skills/skills/incident-readiness/): scrive i runbook degli allarmi definiti qui.
- **Si affianca a**: [`performance-engineering`](/eng-skills/ops-skills/skills/performance-engineering/): fissa i limiti che si controllano prima di un rilascio, da cui un obiettivo di latenza può prendere la sua soglia.
- **Si affianca a**: [`release-rollout`](/eng-skills/ops-skills/skills/release-rollout/): prende dagli obiettivi il numero che ferma un rilascio.
- **Si affianca a**: [`resilience`](/eng-skills/ops-skills/skills/resilience/): decide che cosa succede quando una dipendenza si ferma; per quanto tempo si conservano i log si decide qui.
- **Si affianca a**: [`environments`](/eng-skills/ops-skills/skills/environments/): decide dove girano i servizi e quali impostazioni ricevono.
- **Si affianca a**: [`delivery`](/eng-skills/ops-skills/skills/delivery/): decide quali modifiche eseguono i controlli e quali job bloccano un merge.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le scelte come decisioni, quando `eng-skills` è installato.
- **Si affianca a**: [`data-protection`](/eng-skills/sec-skills/skills/data-protection/), di `sec-skills`: il suo censimento dice quali dati sono personali, e devono restare fuori dai log.
- **Revisore**: [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede log, metriche e obiettivi, in sola lettura.
