---
title: "Skill observability: log, metriche e SLO"
description: "Imposta, controlla e rivede log e misure dei servizi: un contratto di log, richieste tracciabili, nessun dato personale, obiettivi con error budget."
source: "plugins/ops-skills/skills/observability/README.md"
sourceHash: "sha256:c67bfe4b536475b2e25bc1038b0878223f5733e89901573f71e7aad009023765"
---

Imposta log, correlazione, metriche e obiettivi di servizio per uno o più servizi, e lascia dei check che li mantengono
veri. Può anche fare la review di ciò che esiste secondo regole fisse, o descriverlo senza giudicare.

## Perché

Il problema raramente è la prima configurazione. Un mese dopo un servizio scrive `traceId` e l'altro
`Scopes[].TraceId`, un nuovo worker perde l'identificativo, un numero di telefono diventa l'etichetta di una metrica, e un
alert osserva una metrica che nessuno esporta. Questa skill scrive le scelte in un file e le controlla: i nomi dei campi e
dove ciascun servizio li scrive, i flussi da seguire da un capo all'altro, i campi che non devono mai uscire
dall'applicazione e la riga di codice da cui proviene ciascun indicatore attivo. Se la metrica venga davvero esportata lo
verifica la review.

## Casi d'uso

### Seguire una richiesta

- **Contesto:** un ordine arriva al servizio di magazzino con un altro identificativo, e il supporto non riesce a collegare
  i due.
- **Azione:** chiedi di rendere un ordine tracciabile attraverso i servizi.
- **Risultato:** un unico identificativo nei log di entrambi, e un test che fallisce quando una modifica lo perde.

### Preparare un rilascio

- **Contesto:** i servizi vanno in produzione a breve, e nessuno ha guardato che cosa scrivono nei log.
- **Azione:** chiedi una review di logging e monitoraggio.
- **Risultato:** rilievi con gravità fisse e `path:line`, prima i dati personali e i segreti.

### Definire gli obiettivi

- **Contesto:** l'unico target è una frase, "99.9% available".
- **Azione:** chiedi obiettivi di servizio e alert.
- **Risultato:** eventi buoni su eventi validi, una finestra, un error budget con la sua policy, e soglie di alert calcolate
  da uno script.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We can't follow an order from the shop API to the warehouse service in the logs.
Review the logging and monitoring of these services before we go live.
We need SLOs and sensible alerts for this API.
What do these services log, and what do we measure today?
```

I check che lascia nel progetto si eseguono dalla sua radice:

```sh
python3 .ops-skills/scripts/observability.py source
python3 .ops-skills/scripts/observability.py trail --logs artifacts/logs
python3 .ops-skills/scripts/observability.py objectives
```

## Ingressi e uscite

- **File di tailoring**: `.ops-skills/observability.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto, creato la prima volta che imposti il logging o definisci gli obiettivi. Una review non scrive nulla nel
  progetto; una ricognizione può proporre il file, e lo scrive solo se sei d'accordo.
- **Check**, copiati nel progetto. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Check | Comando | Fallisce quando |
  |---|---|---|
  | `log-source` | `source` | un campo sensibile arriva in un log, in un'etichetta di metrica o in uno span; un valore viene inserito dentro un messaggio |
  | `log-trail` | `trail` | un flusso perde il suo identificativo; una riga viola il contratto; un valore di test trapela |
  | `objectives` | `objectives` | a un obiettivo manca una parte; un indicatore attivo non indica alcuna riga di codice; un alert non può mai scattare |

- **File degli obiettivi**: `docs/slo.md`, o quello che il progetto ha già.
- **Review**: rilievi secondo le regole da `OPS-O1` a `OPS-O10`, gravità fisse e un blocco finale leggibile da uno script.
- **Ricognizione**: un report a forma fissa, con `path:line` e senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i check.
- Per `log-trail`, log strutturati, un oggetto JSON per riga, e un test del progetto che esegue il flusso e salva l'output
  di ciascun servizio come `<service>.log`.

## Limiti

- `log-source` legge C# e Java. Un servizio in un altro linguaggio viene indicato come non letto; `log-trail` e
  `objectives` funzionano con qualsiasi linguaggio.
- `log-source` riconosce i campi sensibili dal nome. Non vede un valore sotto un altro nome, un oggetto intero passato al
  log, né ciò che scrive un framework. `log-trail` li intercetta solo quando nei log raccolti compare un valore di test
  dichiarato o il nome di un campo sensibile.
- Scrive regole di alerting solo per un prodotto che il progetto ha indicato e solo per gli indicatori attivi; per gli
  altri, le soglie che `objectives` stampa sono la specifica. Non dice mai che un target proposto è stato misurato.
- Non scrive runbook, non esegue test di carico e non cerca la causa di un singolo incidente.
