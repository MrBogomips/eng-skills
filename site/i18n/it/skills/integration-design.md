---
title: "Skill integration-design: scambi di dati"
description: "Decide come le parti di un sistema e i sistemi esterni si scambiano dati, registra ogni scambio e job e li rivede con regole fisse."
source: "plugins/eng-skills/skills/integration-design/README.md"
sourceHash: "sha256:9ec86925c0e53b20f7c293f0e5bbb99788ecb643703b41f7c1fd90b15a17cc2d"
---

Stabilisce come i dati si muovono fra le parti di un sistema e verso i sistemi che lo circondano, e tiene la risposta
in un unico file: per ogni scambio e ogni job schedulato, quanto può arrivare in ritardo, che cosa succede quando
qualcosa va perso, si ripete o non viene eseguito, e chi se ne accorge.

## Perché

Il design di un nuovo scambio di solito è solido, e di solito è scritto in un documento nuovo con una struttura nuova.
Quanto può essere in ritardo l'altra parte, e che cosa succede a un job la notte in cui non parte, tendono a restare
fuori. Questa skill pone le stesse domande per ogni scambio e ogni job, così la sessione successiva, persona o agente,
trova le risposte in un solo posto e due review si possono confrontare.

## Casi d'uso

### Aggiungere uno scambio o un job

- **Contesto:** i soci devono ricevere un promemoria, e un altro team vuole i tuoi dati nel proprio sistema.
- **Azione:** chiedi di decidere come comunicano le parti.
- **Risultato:** una voce nella scheda per ogni scambio e ogni job, un breve documento per le persone e l'elenco di ciò
  che il codice ancora non fa. Il codice viene scritto solo quando lo chiedi.

### Rivedere prima di farci affidamento

- **Contesto:** i pagamenti stanno per dipendere da messaggi che finora portavano avvisi.
- **Azione:** chiedi di rivedere come le parti si scambiano dati.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`. Non viene modificato nulla.

### Descrivere ciò che c'è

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

## Configurazione

Il file delle impostazioni è `.eng-skills/integration-design.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
del progetto. Lo crea il primo design, con tutti gli scambi e i job che il codice ha; una review, una ricognizione o
una domanda non lo creano. Il file è committato con il progetto. Le sue chiavi stanno nel front matter YAML: stile,
consistenza, garanzia di consegna, broker, scheduler, i fatti che devono essere veri insieme, `exchanges` e `jobs`. Ciò
che non è ancora realizzato è segnato come `planned`; i valori che nessuno ha ancora confermato sono elencati in
`proposed`.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/integration-design.md`, la scheda degli scambi e dei job, vedi
  [Configurazione](#configuration).
- **Guida**: un solo documento per le persone, quello del progetto se c'è, nel percorso indicato dalla chiave `guide`.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/integration-design/references/rules.md) da `INT-E1` a `INT-E7`, `INT-J1`, `INT-J2` e `INT-R1`, e un
  blocco finale che uno script può leggere.
- **Ricognizione**: un [report fisso](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/integration-design/references/survey.md) con `path:line` e senza rilievi.
- **Decisioni**: proposte al registro del progetto; se non c'è, i valori restano nel file delle impostazioni e le
  ragioni nella guida.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo per la registrazione facoltativa delle esecuzioni, solo libreria standard.

## Limiti

- Non c'è un controllo automatico: la review legge il codice, non lo esegue.
- Provata su ASP.NET Core con RabbitMQ e su Spring Boot con Spring Modulith. Le regole non dipendono dallo stack, ma
  altri non sono stati provati.
- I limiti di tempo e i nuovi tentativi di una chiamata, e la scelta del prodotto che ospita un broker, non sono
  trattati: dei primi due si occupa [`resilience`](/eng-skills/ops-skills/skills/resilience/), di `ops-skills`.

## Skill correlate

- **Si affianca a**: [`api-design`](/eng-skills/skills/api-design/): i campi di un messaggio e il contratto di una API.
- **Si affianca a**: [`persistence-design`](/eng-skills/skills/persistence-design/): registra chi legge una tabella; se
  debba leggere una tabella, una vista o una copia si decide qui.
- **Si affianca a**: [`clean-architecture`](/eng-skills/skills/clean-architecture/): come costruire un consumer
  idempotente o un processo con compensazione.
- **Si affianca a**: [`ddd-architect`](/eng-skills/skills/ddd-architect/): gli eventi fra aggregati.
- **Prima di questa**: [`design-simplifier`](/eng-skills/skills/design-simplifier/): decide di che cosa il design può
  fare a meno, compreso un componente troppo grande per il suo carico; come funziona uno scambio si decide qui.
- **Si affianca a**: [`safe-migration`](/eng-skills/skills/safe-migration/): legge `exchanges` per trovare chi usa ciò
  che sta per sparire.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): quando è installata, registra le scelte da cui è difficile
  tornare indietro.
- **Revisore**: [`project-reviewer`](/eng-skills/agents/project-reviewer/): rivede rispetto alle regole di questa skill
  in un contesto suo, in sola lettura.
