---
title: "Skill legacy-modernization: codice senza test"
description: "Modifica il codice esistente senza test in passi verificabili: prima fissa ciò che fa oggi, poi sposta la struttura, infine cambia il comportamento."
source: "plugins/eng-skills/skills/legacy-modernization/README.md"
sourceHash: "sha256:7fb320e16494283a6df2c8f6fb360484a3ada150d186805d5e1357f92eeb036d"
---

Modifica in tre passi, ognuno con il suo commit, il codice che non ha test o confini chiari: i test di ciò che fa oggi,
la nuova struttura, il nuovo comportamento. Scrive anche il piano per un intero servizio, e rivede un branch che
dichiara di spostare soltanto codice.

## Perché

Un agente a cui chiedi di ripulire del vecchio codice e di cambiare una regola di solito fa bene entrambe le cose, in
un'unica modifica. A quel punto nessuno può verificare che la pulizia non abbia cambiato altro, e il confronto con il
vecchio codice, se c'è stato, è andato perso. Questa skill tiene separati i passi e lascia i test nel repository, così
chi legge può controllare ogni passo separatamente dagli altri.

## Casi d'uso

### Ripulire e cambiare una regola

- **Contesto:** un prezzo si calcola dentro un controller, senza test, e uno sconto deve cambiare.
- **Azione:** chiedi entrambe le cose.
- **Risultato:** tre commit su un nuovo branch locale, mai inviato al remoto: i test che passano sul vecchio codice, lo
  spostamento, il nuovo sconto con i suoi nuovi test. I risultati che sembrano errori restano come sono, vengono
  nominati in un test e diventano una domanda per te.

### Pianificare il lavoro su un servizio

- **Contesto:** nessuno osa toccare un servizio su cui si lavorerà per un anno.
- **Azione:** chiedi un piano nel repository.
- **Risultato:** un piano nel repository: le parti per rischio e per frequenza delle modifiche, passi con una fine
  che si può verificare, che cosa resta com'è e quando il lavoro si ferma.

### Rivedere uno spostamento

- **Contesto:** una pull request dichiara di spostare soltanto codice.
- **Azione:** chiedi di rivederla.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`: quali risultati sono diversi
  e se ci sono i test del vecchio comportamento. Non viene modificato nulla.

## Come funziona

Ogni passo si controlla rispetto a quello precedente. Con `steps: commits` i tre passi sono commit su un solo branch; con
`steps: pull-requests` ognuno ha un branch suo, sopra il precedente.

```mermaid
flowchart LR
  accTitle: I tre passi di una modifica a codice senza test
  accDescr: Prima dei test fissano ciò che il codice fa oggi, e devono valere sul codice vecchio. Poi si sposta la struttura, e gli stessi test devono valere ancora. Infine cambia il comportamento, con test nuovi.
  t[1. test di oggi] -->|sul vecchio codice| m[2. struttura]
  m -->|stessi risultati| b[3. comportamento]
%% ink1: t
```

## Uso


Chiedi con parole tue; Claude Code sceglie la skill:

```text
Clean up the price calculation, and start the discount at ten.
Nobody dares to touch this service. Write a plan for the year.
Review this branch: it only moves code.
```

## Configurazione

Il file delle impostazioni è `.eng-skills/legacy-modernization.md`, o il percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto. Lo crea la prima modifica o il primo piano; una review, o una domanda su dove cominciare, non
lo creano. Una modifica lo mette nel suo primo commit. Il file è committato con il progetto. Le sue chiavi stanno nel
front matter YAML:

- `plan`: dove si trova il piano;
- `steps`: come si tengono separati i passi, `commits` o `pull-requests`;
- `pinned_with` e `run`: i test di ciò che il codice fa oggi, e il comando che li esegue;
- `coexisting`: codice vecchio e nuovo in uso insieme, con la condizione, il responsabile e la data della fine;
- `proposed`: ciò che nessuno ha ancora confermato.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/legacy-modernization.md`, vedi [Configurazione](#configuration).
- **Commit**: uno per ogni passo, su un nuovo branch locale. Con `steps: pull-requests`, un branch locale per ogni
  passo, ciascuno sopra il precedente. Quando tu o il progetto dite di non fare commit, o i file hanno già modifiche
  non committate, un file di patch per ogni passo, fuori dal repository.
- **Piano**: un solo documento, in una forma fissa, nel percorso indicato dalla chiave `plan`.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/legacy-modernization/references/rules.md) da `LEG-S1` a `LEG-S3` e da `LEG-P1` a `LEG-P3`, e un blocco
  finale che uno script può leggere.

## Requisiti

- Un modello di classe Sonnet o superiore.
- git.
- Python 3.9 o successivo per la registrazione facoltativa delle esecuzioni, solo libreria standard.

## Limiti

- I test del comportamento di oggi valgono qualcosa una volta eseguiti sul vecchio codice. Dove il progetto non si può
  compilare, la skill li scrive e dice che non sono stati eseguiti.
- La review confronta leggendo: non esegue né il vecchio codice né il nuovo.
- Provata su un servizio Spring Boot con la logica in un controller. Altre piattaforme non sono state provate.

## Skill correlate

- **Si affianca a**: [`clean-architecture`](/eng-skills/skills/clean-architecture/) e
  [`ddd-architect`](/eng-skills/skills/ddd-architect/): che cosa non va nel design, e la struttura a cui arrivare.
- **Si affianca a**: [`test-strategy`](/eng-skills/skills/test-strategy/): quali test servono a un progetto; la sua
  review legge `pinned_with`.
- **Si affianca a**: [`safe-migration`](/eng-skills/skills/safe-migration/): la fine di una vecchia forma i cui
  utilizzatori non vengono rilasciati tutti insieme alla modifica.
- **Revisore**: [`project-reviewer`](/eng-skills/agents/project-reviewer/): rivede rispetto alle regole di questa skill
  in un contesto suo, in sola lettura.
