---
title: "Skill incident-readiness: reperibilità"
description: "Prepara le persone che un allarme sveglia, e trasforma un incidente concluso in azioni di cui qualcuno è responsabile."
source: "plugins/ops-skills/skills/incident-readiness/README.md"
sourceHash: "sha256:dbe7a246125ce40eb090ea3a79dccae0bcb52371e15dad7b20b162c8c06b0f6a"
---

Prepara le persone che un allarme sveglia, e trasforma un incidente concluso in azioni di cui qualcuno è responsabile.
Lascia uno script con tre controlli: uno trova gli allarmi senza runbook, uno le azioni senza un responsabile o una
data, uno ciò che è scaduto. Può anche rivedere ciò che c'è secondo regole fisse, o descriverlo senza giudicare. Non
gestisce un incidente in corso.

## Perché

Dopo una brutta nottata un team scrive buoni runbook per gli allarmi che ha. L'allarme successivo arriva senza, il
runbook che nessuno ha provato nomina un servizio che ha cambiato nome, e metà delle azioni promesse dopo l'incidente
non ha un responsabile. Peggio ancora, il messaggio che dovrebbe svegliare qualcuno può aver smesso di arrivare da
settimane. Questa skill scrive in un file quali allarmi svegliano una persona, quando sono stati provati l'ultima volta
ciascun runbook e la notifica stessa, e chi ha promesso che cosa entro quando, e lascia uno script che dice che cosa
manca.

## Casi d'uso

### Entrare in reperibilità

- **Contesto:** dal mese prossimo qualcuno è reperibile di notte, e gli allarmi sono stati scritti nel corso degli anni.
- **Azione:** chiedi di fare in modo che chi viene svegliato sappia che cosa fare.
- **Risultato:** un runbook per ogni allarme che sveglia qualcuno, verificato sul repository, un elenco di ciò che solo
  una persona può provare, e un controllo che fallisce finché non è stato provato.

### Scrivere l'analisi di un incidente

- **Contesto:** l'incidente è concluso; restano una chat, qualche log e la promessa di fare meglio.
- **Azione:** chiedi l'analisi, per il team e, se serve, per le persone che ne hanno subito gli effetti.
- **Risultato:** una cronologia con la fonte di ogni evento, cause che non incolpano nessuno, e una tabella di azioni
  con responsabile, data e un modo per capire che ciascuna ha funzionato. Ciò che nessuno ha confermato è segnato come
  proposto.

### Capire quanto sei pronto

- **Contesto:** si avvicina un periodo intenso, o erediti un sistema.
- **Azione:** chiedi che cosa sveglia chi, e che cosa fa a quel punto chi è stato svegliato, oppure chiedi una review.
- **Risultato:** una descrizione che non giudica, o una review con gravità fisse, entrambe con `path:line`.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Our pumps get a night rota in spring: does every alarm have instructions?
Write up Tuesday's outage, for the team and for the residents.
Review our runbooks and how a page reaches us.
What happens today when an alarm goes off at night?
```

Quando la skill modifica qualcosa, copia il suo script nel progetto. Eseguilo dalla radice del progetto, con
`--tailoring <path>` se il file delle impostazioni non è nella posizione predefinita:

```sh
python3 .ops-skills/scripts/incidents.py runbooks
python3 .ops-skills/scripts/incidents.py actions
python3 .ops-skills/scripts/incidents.py due
```

La skill aggiunge alla CI solo i controlli che hanno già qualcosa da leggere, e nomina gli altri: `actions`, per
esempio, aspetta la prima analisi. Il primo `due` fallisce finché una persona non ha provato i runbook e inviato una
notifica di prova: serve proprio a questo. Esegui i primi due a ogni modifica, `due` una volta alla settimana, mai come
condizione per il merge. Finché `runbooks` fallisce su allarmi di cui non avevi chiesto, gira insieme a `due`.

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/incident-readiness.md`, o del percorso indicato
dall'`AGENTS.md` / `CLAUDE.md` del progetto. La skill crea il file quando prepara chi è reperibile o scrive l'analisi di
un incidente, e scrive solo quella parte. Una review o una descrizione non lo creano. Il file è committato con il
progetto.

| Chiave | Che cosa imposta |
|---|---|
| `alarms` | i file delle regole di allarme, l'etichetta che sveglia una persona, dove è indicato il runbook, e gli allarmi tenuti in un altro prodotto |
| `runbooks` | come un runbook scrive la data della sua ultima prova, e l'età oltre la quale una prova è troppo vecchia; 180 giorni se manca |
| `paging` | come un allarme raggiunge una persona, quando lo si è provato l'ultima volta, e ogni quanto lo si prova; 31 giorni se manca |
| `actions` | la cartella delle analisi, e le colonne della loro tabella delle azioni |
| `severities` | la scala di gravità: un esempio, chi viene avvisato ed entro quanto |
| `proposed` | le chiavi i cui valori nessuno ha confermato |
| `known` | i rilievi che c'erano già: vengono stampati, ma solo quelli nuovi fanno fallire; per un allarme senza runbook, e per tutto ciò che è scaduto, serve anche una decisione accettata |

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata sul percorso assoluto di una cartella, ogni esecuzione della
skill e del suo script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Ingressi e uscite

- **File delle impostazioni**: `.ops-skills/incident-readiness.md`, scritto dalla skill, vedi
  [Configurazione](#configuration).
- **Modifiche**: runbook, analisi degli incidenti nella cartella indicata da `actions`, CI, e regole di allarme quando lo
  chiedi.
- **Script dei controlli**: `.ops-skills/scripts/incidents.py`, copiato dalla skill.
- **[Controlli](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/incident-readiness/references/checks.md)**. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Fallisce quando |
  |---|---|
  | `runbooks` | un allarme che sveglia una persona non indica un runbook, o ne indica uno che non esiste |
  | `actions` | un'azione di un'analisi non ha un responsabile o non ha una data |
  | `due` | un runbook tenuto nel progetto non è mai stato provato, o non negli ultimi 180 giorni; nessuna notifica di prova negli ultimi 31; un'azione aperta ha superato la sua data. Puoi impostare altre cifre |

- **Decisioni**: proposte al registro del progetto; se non c'è, restano nel file delle impostazioni.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/incident-readiness/references/rules.md) da `OPS-I1` a `OPS-I10`, gravità fisse e un blocco finale che uno
  script può leggere. Non scrive nulla nel progetto.
- **Ricognizione**: un report in forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i controlli.
- Facoltative, dal plugin `eng-skills`: `technical-writing` per la stesura, `adr` per registrare le scelte.
- Regole di allarme nel formato di Prometheus. Gli allarmi di un altro prodotto si elencano a mano nel file delle
  impostazioni, e nulla si accorge di uno nuovo.

## Limiti

- Non invia notifiche a nessuno, non riavvia nulla e non esegue alcun runbook su un sistema in funzione: le prove e le
  notifiche di prova sono compito di una persona.
- `runbooks` controlla che un runbook ci sia. Se i suoi comandi esistono e funzionano ancora lo dicono la review e la
  prova. Un runbook a un indirizzo web viene nominato, non letto.
- `actions` legge le azioni scritte in una tabella. Un file che non ne ha viene nominato, non letto.
- Non dice quali allarmi avere, né su quali obiettivi.

## Skill correlate

- **Si affianca a**: [`observability`](/eng-skills/ops-skills/skills/observability/): definisce gli obiettivi e gli allarmi di cui questa skill scrive i runbook.
- **Si affianca a**: [`resilience`](/eng-skills/ops-skills/skills/resilience/): ripristina i dati, e decide che cosa succede quando una dipendenza si ferma.
- **Si affianca a**: [`release-rollout`](/eng-skills/ops-skills/skills/release-rollout/): ritira una versione difettosa, che è spesso ciò che un runbook chiede di fare.
- **Si affianca a**: [`technical-writing`](/eng-skills/skills/technical-writing/): la stesura di runbook e analisi, quando `eng-skills` è installato.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le scelte come decisioni, quando `eng-skills` è installato.
- **Revisore**: [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede i runbook, la notifica e le azioni dopo un incidente, in sola lettura.
