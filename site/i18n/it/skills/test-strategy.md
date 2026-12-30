---
title: "Skill test-strategy: come si testa"
description: "Registra come un progetto fa i test, li scrive e li rivede di conseguenza, e segnala i test saltati senza motivo o data, o scaduti."
source: "plugins/eng-skills/skills/test-strategy/README.md"
sourceHash: "sha256:ddf0a8070a95f5b47786905cdcf2169f3ecd487f6d48063e6016523fc1ddbfb0"
---

Stabilisce come un progetto fa i test e tiene la risposta in un unico file con chiavi fisse. I nuovi test la seguono,
un revisore indipendente giudica in base a essa, e un piccolo controllo segnala i test saltati senza motivo, senza data
o con una data passata.

## Perché

Chiedi due volte dei test e ottieni due risposte alle stesse domande: se il database è reale, se la coda è sostituita,
chi costruisce i dati. Ogni risposta è ragionevole, e nessuna è scritta dove la sessione successiva la trova. Questa
skill le scrive una volta sola. Dà anche alle review dei test un'unica forma, con regole e gravità che restano le
stesse, così due review si possono confrontare.

## Casi d'uso

### Stabilire come il progetto fa i test

- **Contesto:** i test usano un database in memoria, tre sono disattivati e nessuno ricorda perché.
- **Azione:** chiedi di decidere come si testa il sistema.
- **Risultato:** le scelte in un file, una breve guida che dice quale test scrivere per quale modifica, e ogni test
  saltato riattivato o datato. I test esistenti possono cambiare; nessuno viene eliminato senza chiedertelo.

### Scrivere i test di una modifica

- **Contesto:** un branch aggiunge un comportamento e non ha test.
- **Azione:** chiedi i suoi test.
- **Risultato:** test che seguono le scelte scritte nella scheda. Un test che fallisce perché il codice è sbagliato
  resta rosso, e la risposta si apre con quello.

### Rivedere i test di un branch

- **Contesto:** i test passano, e vuoi sapere se dimostrano qualcosa.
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

## Configurazione

Il file delle impostazioni è `.eng-skills/test-strategy.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
progetto. Viene creato quando stabilisci la strategia o fai scrivere dei test; una review o una ricognizione non lo
creano. Se è scritto per i test di una sola modifica, contiene solo le chiavi che servono a quella modifica. Il file è
committato con il progetto.

Le sue chiavi stanno nel front matter YAML: livelli, che cos'è un'unità, che cosa è reale e che cosa è sostituito,
isolamento, orologio, flussi end-to-end, dati di test, strumenti. Il testing property-based e il mutation testing sono
attivi per i punti che indichi, oppure `none`. I valori che nessuno ha ancora confermato sono elencati in `proposed`.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/test-strategy.md`, vedi [Configurazione](#configuration).
- **Guida**: un solo documento per le persone, quello del progetto se c'è, nel percorso indicato dalla chiave `guide`,
  e una riga in `AGENTS.md` o in `CLAUDE.md` che vi rimanda.
- **[Controllo](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/test-strategy/references/checks.md)** `skipped-tests`, uno script copiato in `.eng-skills/test-strategy/skipped_tests.py`.
  Fallisce quando un test saltato non ha un motivo, non ha una data o ne ha una passata. La data va nel motivo,
  `YYYY-MM-DD`, ed è l'ultimo giorno buono: `[Fact(Skip = "The scanner is being repaired. Until 2027-03-31")]`. Esce
  con 0 se è superato, 1 se è fallito, 2 se non è stato eseguito. Quando il progetto ha la CI, va nel job dei test.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/test-strategy/references/rules.md) da `TST-S1` a `TST-S9`, `TST-D1` e `TST-D2`, gravità fisse e un
  blocco finale che uno script può leggere; un difetto del codice non ha una regola. Non scrive nulla nel progetto.
  Quando c'è un `.eng-skills/legacy-modernization.md`, vi legge quali test fissano ciò che fa il vecchio codice.
- **Ricognizione**: i test per livello, i test saltati e che cosa è sostituito, con conteggi e `path:line`, e senza
  rilievi.
- **Decisioni**: proposte al registro del progetto; se non c'è, restano nel file delle impostazioni.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo, solo libreria standard.
- Per eseguire i test: la toolchain del progetto, e Docker quando i suoi test avviano container.

## Limiti

- Il controllo legge C# e Java. In un progetto che non ha né l'uno né l'altro esce con 2, quindi lì la skill non lo
  aggiunge: scrive lo stesso controllo con gli strumenti del progetto, oppure dice che i test saltati non sono
  controllati.
- Un motivo scritto come costante viene riportato come avviso, non controllato. Una classe saltata conta come un solo
  test saltato.
- Non vede i test saltati in base a una condizione o per una scelta fatta mentre il test gira, `enabled = false` di
  TestNG, `Explicit` di xUnit, né la maggior parte degli attributi che il progetto definisce da sé.
- Non misura la copertura e non indaga perché un singolo test fallisce.
- I test dell'interfaccia utente sono fuori ambito.
- Una review compila ed esegue il codice del branch sulla tua macchina, in una copia. Se non ti fidi di quel codice,
  chiedi una review fatta solo leggendo.

## Skill correlate

- **Si affianca a**: [`ddd-architect`](/eng-skills/skills/ddd-architect/) e
  [`clean-architecture`](/eng-skills/skills/clean-architecture/): i test di architettura.
- **Si affianca a**: [`legacy-modernization`](/eng-skills/skills/legacy-modernization/): i test che fissano ciò che fa
  il vecchio codice prima che venga modificato; i suoi piani rimandano a questa scheda.
- **Si affianca a**: [`codebase-conventions`](/eng-skills/skills/codebase-conventions/): lascia a questa skill che cosa
  si testa, e come.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): quando è installata, registra le scelte da cui è difficile
  tornare indietro.
- **Revisore**: [`test-reviewer`](/eng-skills/agents/test-reviewer/): rivede i test in un contesto suo. Esegue e rompe
  solo una copia del progetto, in una cartella temporanea.
