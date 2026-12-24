---
title: "Skill incident-readiness: reperibilità"
description: "Prepara chi è reperibile e impara dagli incidenti: un runbook provato per ogni allarme, analisi senza colpevoli e check su ciò che manca o è scaduto."
source: "plugins/ops-skills/skills/incident-readiness/README.md"
sourceHash: "sha256:572727b4795ffcf89ab357779ee0f37511d0829b6dbb0ef0dd608e4acadf2011"
---

Prepara le persone che un allarme sveglia, e trasforma un incidente concluso in azioni di cui qualcuno è responsabile.
Lascia tre check: uno trova gli allarmi senza runbook, uno trova le azioni senza un responsabile o una data, uno trova ciò
che è scaduto. Può anche fare la review di ciò che esiste secondo regole fisse, o descriverlo senza giudicare. Non gestisce
un incidente in corso.

## Perché

Dopo una brutta nottata un team scrive buoni runbook per gli allarmi che ha. L'allarme successivo arriva senza, il runbook
che nessuno ha provato nomina un servizio che ha cambiato nome, e metà delle azioni promesse dopo l'incidente non ha un
responsabile. La cosa peggiore: il messaggio che dovrebbe svegliare qualcuno può aver smesso di arrivare da settimane.
Questa skill scrive in un file quali allarmi svegliano una persona, quando ciascun runbook e la catena di notifica stessa
sono stati provati l'ultima volta, e chi ha promesso che cosa entro quando, e lascia uno script che dice che cosa manca.

## Casi d'uso

### Entrare in reperibilità

- **Contesto:** dal mese prossimo qualcuno è reperibile di notte, e gli allarmi sono stati scritti nel corso degli anni.
- **Azione:** chiedi di assicurarti che chi viene svegliato sappia che cosa fare.
- **Risultato:** un runbook per ogni allarme che sveglia qualcuno, verificato rispetto al repository, un elenco di ciò che
  solo una persona può provare, e un check che fallisce finché non è stato provato.

### Scrivere l'analisi di un incidente

- **Contesto:** l'incidente è concluso; restano una chat, qualche log e la promessa di fare meglio.
- **Azione:** chiedi il resoconto, per il team e, se serve, per le persone coinvolte.
- **Risultato:** una cronologia con la fonte di ogni evento, cause che non incolpano nessuno, e una tabella di azioni con
  responsabile, data e un modo per capire che ciascuna ha funzionato. Ciò che nessuno ha confermato è segnato come proposto.

### Capire quanto si è pronti

- **Contesto:** si avvicina un periodo intenso, o si eredita un sistema.
- **Azione:** chiedi che cosa sveglia chi e che cosa fa a quel punto, oppure chiedi una review.
- **Risultato:** una descrizione che non giudica, o una review con gravità fisse, entrambe con `path:line`.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Our pumps get a night rota in spring: does every alarm have instructions?
Write up Tuesday's outage, for the team and for the residents.
Review our runbooks and how a page reaches us.
What happens today when an alarm goes off at night?
```

Quando cambia qualcosa, la skill copia il suo script nel progetto. Eseguilo dalla radice del progetto, con
`--tailoring <path>` se il file di tailoring non è nella posizione predefinita:

```sh
python3 .ops-skills/scripts/incidents.py runbooks
python3 .ops-skills/scripts/incidents.py actions
python3 .ops-skills/scripts/incidents.py due
```

Il primo `due` fallisce finché una persona non ha provato i runbook e inviato una notifica di prova: è il suo scopo. Esegui
i primi due a ogni modifica, `due` una volta alla settimana, mai come condizione per il merge.

## Ingressi e uscite

- **File di tailoring**: le scelte del progetto, in `.ops-skills/incident-readiness.md` o nel percorso indicato dal suo
  `AGENTS.md` / `CLAUDE.md`. I valori che nessuno ha confermato sono elencati in `proposed`. I rilievi che c'erano già vanno
  in `known` e non fanno fallire; per un allarme senza runbook, e per tutto ciò che è scaduto, serve anche una decisione
  accettata.
- **Modifiche**: runbook, analisi degli incidenti, CI, e regole di alerting quando lo chiedi.
- **[Check](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/incident-readiness/references/checks.md)**, copiati nel progetto. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Check | Fallisce quando |
  |---|---|
  | `runbooks` | un allarme che sveglia una persona non indica un runbook, o ne indica uno che non esiste |
  | `actions` | un'azione di un'analisi non ha un responsabile o una data |
  | `due` | un runbook tenuto nel progetto non è mai stato provato, o non negli ultimi 180 giorni; nessuna notifica di prova negli ultimi 31; un'azione aperta ha superato la sua data. Puoi impostare altri valori |

- **Decisioni**: proposte al registro del progetto; senza un registro restano nel file di tailoring.
- **Review**: rilievi secondo le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/incident-readiness/references/rules.md) da `OPS-I1` a `OPS-I10`, gravità fisse e un blocco finale
  leggibile da uno script. Non scrive nulla nel progetto.
- **Ricognizione**: un report a forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i check.
- Facoltative, dal plugin `eng-skills`: `technical-writing` per la stesura, `adr` per registrare le scelte.
- Regole di alerting nel formato di Prometheus. Gli allarmi di un altro prodotto si elencano a mano nel file di tailoring,
  e nulla si accorge di uno nuovo.

## Limiti

- Non invia notifiche a nessuno, non riavvia nulla e non esegue alcun runbook su un sistema in funzione: le prove e le
  notifiche di prova sono compito di una persona.
- `runbooks` controlla che un runbook ci sia. Se i suoi comandi esistono e funzionano ancora spetta alla review e alla prova.
  Un runbook a un indirizzo web viene citato, non letto.
- `actions` legge le azioni scritte in una tabella. Un file che non ne ha viene citato, non letto.
- Non dice quali allarmi avere, né su quali obiettivi.

## Skill correlate

- **Si abbina a**: [`observability`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/observability/README.md): definisce gli obiettivi e gli alert di cui questa skill scrive i runbook.
- **Si abbina a**: [`resilience`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/resilience/README.md): ripristina i dati, e decide che cosa succede quando una dipendenza si ferma.
- **Si abbina a**: [`release-rollout`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/release-rollout/README.md): ritira una versione difettosa, che è spesso ciò che un runbook richiede.
