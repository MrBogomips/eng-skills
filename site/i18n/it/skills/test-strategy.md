---
title: "Skill test-strategy: come si testa"
description: "Registra come un progetto fa i test, li scrive e li rivede di conseguenza, e segnala i test saltati senza motivo o data, o scaduti."
source: "plugins/eng-skills/skills/test-strategy/README.md"
sourceHash: "sha256:9d01be08a49da9350ef9698b08eefd87986b24a990abf546bf4a0658855c6e99"
---

Stabilisce come un progetto fa i test e tiene la risposta in un unico file con chiavi fisse. I nuovi test la
seguono, un revisore indipendente giudica in base a essa e un piccolo controllo segnala i test saltati senza
motivo, senza data o con una data passata.

## Perché

Chiedi due volte dei test e ottieni due risposte alle stesse domande: il database è reale, la coda è sostituita,
chi costruisce i dati. Ogni risposta è ragionevole, e nessuna è scritta dove la sessione successiva la possa
trovare. Questa skill le scrive una volta per tutte. Dà anche alle review dei test un'unica forma, con regole e
gravità che non cambiano, così che due review si possano confrontare.

## Casi d'uso

### Stabilire come il progetto fa i test

- **Contesto:** i test usano un database in memoria, tre sono disattivati e nessuno ricorda perché.
- **Azione:** chiedi di decidere come si testa il sistema.
- **Risultato:** le scelte in un file, una breve guida che dice quale test scrivere per quale modifica, e ogni test
  saltato riattivato o datato. I test esistenti possono cambiare; nessuno viene eliminato senza chiedertelo.

### Scrivere i test di una modifica

- **Contesto:** un branch aggiunge un comportamento e non ha test.
- **Azione:** chiedi i suoi test.
- **Risultato:** test che seguono le scelte registrate. Un test che fallisce perché il codice è sbagliato resta
  rosso, e la risposta si apre da lì.

### Review dei test di un branch

- **Contesto:** i test passano e vuoi sapere se dimostrano qualcosa.
- **Azione:** chiedi di rivederli prima del merge.
- **Risultato:** un report di un agente separato, che inoltre, quando gli strumenti del progetto sono disponibili,
  rompe una copia del codice per vedere se un test se ne accorge.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Decide how we test this system.
Write the tests for this branch.
Review the tests of this branch before we merge.
What do our tests replace with mocks?
```

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/test-strategy.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto: livelli, che cos'è un'unità, che cosa è reale e che cosa è sostituito, isolamento, orologio, flussi
  end-to-end, dati di test, strumenti. Il testing property-based e il mutation testing sono attivi per i punti che
  indichi, oppure `none`. I valori che nessuno ha ancora confermato sono elencati in `proposed`. Viene scritto
  quando stabilisci la strategia o fai scrivere i test, mai da una review.
- **Guida**: un documento per le persone, quello del progetto se c'è, e una riga in `AGENTS.md` o in `CLAUDE.md` che
  vi rimanda.
- **[Controllo](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/test-strategy/references/checks.md)** `skipped-tests`, uno script copiato in `.eng-skills/test-strategy/skipped_tests.py`.
  Fallisce quando un test saltato non ha un motivo, non ha una data o ne ha una passata. La data va nel motivo,
  `YYYY-MM-DD`, ed è l'ultimo giorno valido: `[Fact(Skip = "The scanner is being repaired. Until 2027-03-31")]`.
  Exit code 0 superato, 1 fallito, 2 non eseguito.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/test-strategy/references/rules.md) da `TST-S1` a `TST-S9`, `TST-D1` e `TST-D2`, gravità fisse e un
  blocco finale leggibile da uno script; un difetto del codice non ha una regola. Non scrive nulla nel progetto.
- **Ricognizione**: i test per livello, i test saltati e che cosa è sostituito, con conteggi e `path:line`, e
  senza rilievi.
- **Decisioni**: proposte al registro del progetto; se non c'è, restano nel file di tailoring.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo, solo libreria standard.
- Per eseguire i test: la toolchain del progetto, e Docker quando i suoi test avviano container.

## Limiti

- Il controllo legge C# e Java. In un progetto senza nessuno dei due esce con 2, quindi la skill non ve lo
  aggiunge: scrive lo stesso controllo con gli strumenti del progetto, oppure dice che i test saltati non sono
  controllati.
- Un motivo scritto come costante viene riportato come avviso, non controllato. Una classe saltata conta come un
  solo test saltato.
- Non vede i test saltati in base a una condizione o per scelta fatta durante l'esecuzione, `enabled = false` di TestNG, `Explicit` di
  xUnit, né la maggior parte degli attributi definiti dal progetto stesso.
- Non misura la copertura e non indaga perché un test fallisce.
- I test di architettura sono compito di [`ddd-architect`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/ddd-architect/README.md) e
  [`clean-architecture`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/clean-architecture/README.md); i test dell'interfaccia utente sono fuori ambito.

## Agenti

- `test-reviewer`: esegue la review dei test in un contesto proprio. Esegue e rompe solo una copia del progetto,
  in una cartella temporanea. Compila ed esegue il codice del branch sulla tua macchina: se non ti fidi di quel
  codice, chiedi una review fatta solo leggendolo.
