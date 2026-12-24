---
title: "Skill safe-migration: modifiche senza fermi"
description: "Pianifica come cambiare o rimuovere ciò che altri usano, a sistema acceso, con responsabile e scadenza, e blocca in CI rimozioni non previste."
source: "plugins/eng-skills/skills/safe-migration/README.md"
sourceHash: "sha256:159bb7d5164c001ecffafb5f751edd677e2a966329fceb1210f9a5cd1be4d7dc"
---

Modifica ciò che altri usano senza fermarli: un piano per ogni modifica dice chi usa la vecchia forma, che cosa
porta ogni fase, come tornare indietro e chi rimuove la vecchia forma ed entro quando. Un controllo in CI rifiuta
una migrazione che rimuove qualcosa di cui nessun piano parla.

## Perché

Aggiungere la nuova forma accanto alla vecchia è la parte che di solito riesce. La chiusura no: la rimozione
finisce in una nota senza data e senza responsabile, così la vecchia forma resta per anni, oppure qualcuno la
elimina mentre un altro team la legge ancora. Questa skill mette per iscritto la conclusione fin dal primo giorno
e affida a uno script il compito di vigilare.

## Casi d'uso

### Cambiare qualcosa in uso

- **Contesto:** una colonna ha il nome sbagliato, due copie del servizio girano in parallelo e l'app di un altro team
  legge la tabella.
- **Azione:** chiedi la ridenominazione.
- **Risultato:** la prima fase in codice e migrazioni, e un piano con utilizzatori, fasi, la strada per tornare
  indietro, il responsabile e la data della rimozione. La rimozione stessa aspetta un branch tutto suo.

### Review di un branch che rimuove o rinomina

- **Contesto:** un branch rinomina una colonna e va in produzione venerdì.
- **Azione:** chiedi di rivederlo prima del rilascio.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`. Non viene modificato
  nulla.

### Trovare ciò che è rimasto a metà

- **Contesto:** vecchio e nuovo convivono in diversi punti e nessuno ricorda perché.
- **Azione:** chiedi che cosa è migrato solo a metà.
- **Risultato:** ogni modifica con la forma vecchia e quella nuova, la data e il responsabile quando sono scritti, e
  i punti rimasti.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Rename the column contact to email, without stopping the service.
Can we drop the old report endpoint?
Review this branch before we release it: it removes a table.
What is deprecated here, and until when?
```

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/safe-migration.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto: la cartella dei piani, le cartelle delle migrazioni, il branch con cui confrontare.
- **Piani**: un file Markdown per ogni modifica, nella cartella indicata dal tailoring. Quelli conclusi restano, con
  `phase: done`.
- **Controllo**: [`planned-removals`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/references/checks.md), uno script che il progetto conserva ed esegue in CI. Esce con
  0 se superato, 1 se fallito e 2 se non eseguito.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/references/rules.md) da `MIG-P1` a `MIG-P7` e `MIG-K1`, e un blocco finale leggibile
  da uno script.
- **Ricognizione**: un [report fisso](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/references/survey.md) con `path:line` e senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e `git` per il controllo, solo libreria standard.

## Limiti

- Il controllo legge file SQL e migrazioni di EF Core; per gli altri tipi dichiara di non essere stato eseguito,
  finché un piano o il tailoring non nomina il file. Vede un branch alla volta, non che cos'altro esce nello stesso
  rilascio.
- Un piano scaduto viene elencato e non fa fallire nulla.
- La strada per tornare indietro la prova chi esegue la fase: la skill la richiede e non può dimostrarla.
- Provata su Spring Boot con Flyway e PostgreSQL, con due copie in parallelo. Le migrazioni di EF Core sono coperte
  solo dai test dello script.
- Ciò che rompe i client di una API o di un messaggio lo individua [`api-design`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/api-design/README.md); quale
  database e quali tabelle sono compito di [`persistence-design`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/persistence-design/README.md). Le strategie di
  rilascio e i feature flag non sono trattati.

## Agenti

- `project-reviewer`: esegue la review rispetto alle regole di questa skill in un contesto proprio, in sola lettura.
