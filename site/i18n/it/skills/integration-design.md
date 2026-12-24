---
title: "Skill integration-design: scambi di dati"
description: "Decide come le parti di un sistema e i sistemi esterni si scambiano dati, registra ogni scambio e job e li rivede con regole fisse."
source: "plugins/eng-skills/skills/integration-design/README.md"
sourceHash: "sha256:83597e9b05cf61c07b05791954f7c5ba28b6ff49e4435bc9146b5d04d9e26519"
---

Stabilisce come i dati si muovono fra le parti di un sistema e verso i sistemi che lo circondano, e tiene la
risposta in un unico file: per ogni scambio e ogni job schedulato, quanto può arrivare in ritardo, che cosa
succede quando qualcosa va perso, si ripete o non viene eseguito, e chi se ne accorge.

## Perché

Il design di un nuovo scambio di solito è solido, e di solito è scritto in un documento nuovo con una struttura
nuova. Quanto può essere in ritardo l'altra parte, e che cosa succede a un job la notte in cui non parte, tendono
a restare fuori. Questa skill pone le stesse domande per ogni scambio e ogni job, così la sessione successiva,
persona o agente, trova le risposte in un solo posto e due review si possono confrontare.

## Casi d'uso

### Aggiungere uno scambio o un job

- **Contesto:** i soci devono ricevere un promemoria, e un altro team vuole i tuoi dati nel proprio sistema.
- **Azione:** chiedi di decidere come comunicano le parti.
- **Risultato:** una voce nel record per ogni scambio e job, un breve documento per le persone e l'elenco di ciò che
  il codice ancora non fa. Il codice viene scritto solo quando lo chiedi.

### Review prima di farci affidamento

- **Contesto:** i pagamenti stanno per dipendere da messaggi che finora trasportavano avvisi.
- **Azione:** chiedi di rivedere come le parti si scambiano dati.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`. Non viene modificato
  nulla.

### Descrivere l'esistente

- **Contesto:** prendi in carico un sistema e vuoi sapere chi parla con chi.
- **Azione:** chiedi come comunicano le parti e che cosa gira a orari prestabiliti.
- **Risultato:** scambi, job, transazioni e impostazioni del broker, ciascuno con il suo punto nel codice, senza
  giudizi.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Decide how the accounting office gets our closed firings.
Do we need a broker for this?
Review how the parts of this system exchange data.
What runs on a schedule here?
```

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/integration-design.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
  del progetto: stile, consistenza, garanzia di consegna, broker, scheduler, i fatti che devono essere veri
  insieme, `exchanges` e `jobs`. I valori che nessuno ha ancora confermato sono elencati in `proposed`. Lo scrive
  un design, mai una review né una ricognizione.
- **Guida**: un documento per le persone, quello del progetto se c'è.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/integration-design/references/rules.md) da `INT-E1` a `INT-E7`, `INT-J1`, `INT-J2` e `INT-R1`, e un
  blocco finale leggibile da uno script.
- **Ricognizione**: un [report fisso](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/integration-design/references/survey.md) con `path:line` e senza rilievi.
- **Decisioni**: proposte al registro del progetto; se non c'è, i valori restano nel file di tailoring e le
  motivazioni nella guida.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo per il registro facoltativo delle esecuzioni, solo libreria standard.

## Limiti

- Non ha un controllo automatico: la review legge il codice, non lo esegue.
- Provata su ASP.NET Core con RabbitMQ e su Spring Boot con Spring Modulith. Le regole non dipendono dallo stack,
  ma altri non sono stati provati.
- I campi di un messaggio e il contratto di una API sono compito di [`api-design`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/api-design/README.md); come
  realizzare un consumer idempotente o un processo con compensazione, di [`clean-architecture`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/clean-architecture/README.md);
  gli eventi fra aggregati, di [`ddd-architect`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/ddd-architect/README.md). I limiti di tempo e i retry di una
  chiamata, e la scelta del prodotto che ospita un broker, non sono trattati.

## Agenti

- `project-reviewer`: esegue la review rispetto alle regole di questa skill in un contesto proprio, in sola lettura.
