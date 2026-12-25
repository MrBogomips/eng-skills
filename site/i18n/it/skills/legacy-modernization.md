---
title: "Skill legacy-modernization: codice senza test"
description: "Modifica il codice esistente senza test in passi verificabili: prima fissa ciò che fa oggi, poi sposta la struttura, infine cambia il comportamento."
source: "plugins/eng-skills/skills/legacy-modernization/README.md"
sourceHash: "sha256:3cfae70f6c18fddaf3bd6e8d1a4fdb0941676906e32c7129b2b68a3ee801cdc5"
---

Modifica in tre passi, ognuno con il proprio commit, il codice che non ha test o confini chiari: i test di ciò che fa
oggi, la nuova struttura, il nuovo comportamento. Scrive anche il piano per un intero servizio e fa la review di un
branch che dichiara di spostare soltanto codice.

## Perché

Un agente a cui si chiede di ripulire del vecchio codice e di cambiare una regola di solito fa bene entrambe le cose, ma
in un'unica modifica. A quel punto nessuno può verificare che la pulizia non abbia cambiato altro, e il confronto con il
vecchio codice, se c'è stato, è andato perso. Questa skill tiene separati i passi e lascia i test nel repository, così
chi legge può controllare ogni passo da solo.

## Casi d'uso

### Ripulire e cambiare una regola

- **Contesto:** un prezzo si calcola dentro un controller, senza test, e uno sconto deve cambiare.
- **Azione:** chiedi entrambe le cose.
- **Risultato:** tre commit su un nuovo branch locale, mai inviati al repository remoto: i test che passano sul vecchio
  codice, lo spostamento, il nuovo sconto con i suoi test. I risultati che sembrano errori restano come sono, compaiono
  nel nome di un test e diventano una domanda per te.

### Pianificare il lavoro su un servizio

- **Contesto:** nessuno osa toccare un servizio su cui si lavorerà per un anno.
- **Azione:** chiedi un piano nel repository.
- **Risultato:** un piano nel repository: le parti ordinate per rischio e per frequenza delle modifiche, passi con una
  fine verificabile, che cosa resta com'è e quando il lavoro si ferma.

### Review di uno spostamento

- **Contesto:** una pull request dichiara di spostare soltanto codice.
- **Azione:** chiedi di rivederla.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`: quali risultati cambiano e se
  ci sono i test del vecchio comportamento. Non viene modificato nulla.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Clean up the price calculation, and start the discount at ten.
Nobody dares to touch this service. Write a plan for the year.
Review this branch: it only moves code.
```

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/legacy-modernization.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto: `plan`, `steps`, `pinned_with`, `run`, `coexisting`. Ciò che nessuno ha confermato è elencato in `proposed`.
  Lo scrive una modifica o un piano, mai una review.
- **Commit**: uno per ogni passo, su un nuovo branch locale. Se tu o il progetto dite di non fare commit, o se i file
  hanno già modifiche non committate, un file di patch per ogni passo.
- **Piano**: un solo documento, in una forma fissa.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/legacy-modernization/references/rules.md) da `LEG-S1` a `LEG-S3` e da `LEG-P1` a `LEG-P3`, e un blocco finale leggibile
  da uno script.

## Requisiti

- Un modello di classe Sonnet o superiore.
- git.
- Python 3.9 o successivo per la registrazione facoltativa delle esecuzioni, solo libreria standard.

## Limiti

- I test del comportamento attuale valgono qualcosa solo dopo che sono stati eseguiti sul vecchio codice. Dove il
  progetto non si può compilare, la skill li scrive e dichiara che non sono stati eseguiti.
- La review confronta leggendo: non esegue né il vecchio codice né il nuovo.
- Provata su un servizio Spring Boot con la logica in un controller. Altre piattaforme non sono state provate.
- I difetti di progettazione sono compito di [`clean-architecture`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/clean-architecture/README.md) e
  [`ddd-architect`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/ddd-architect/README.md), quali test servono a un progetto lo stabilisce
  [`test-strategy`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/test-strategy/README.md), le modifiche visibili a chi sta fuori dal codice le segue
  [`safe-migration`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/README.md).

## Agenti

- `project-reviewer`: esegue la review rispetto alle regole di questa skill in un contesto proprio, in sola lettura.
