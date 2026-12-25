---
title: "Skill release-rollout: rilasci e flag"
description: "Decide come una nuova versione raggiunge gli utenti, cosa la ferma e come si torna indietro, e tiene in ordine i feature flag con controlli in CI."
source: "plugins/ops-skills/skills/release-rollout/README.md"
sourceHash: "sha256:752331bd86d912293f77ddcc7114629b2fe2bf7b2871017c2edd345c44933407"
---

Decide chi riceve per primo una nuova versione, che cosa la ferma e come la si ritira, e tiene in ordine i
feature flag. Lascia tre controlli: uno confronta i flag con il codice, due segnalano ciò che il tempo rende
superato. Può anche fare la review di ciò che c'è rispetto a regole fisse, o descriverlo senza giudicarlo. Prepara
i rilasci e non ne esegue mai uno.

## Perché

Dopo un rilascio andato male, il successivo si pianifica con cura: prima un solo server, un numero da tenere
d'occhio, un rollback riparato. Al rilascio dopo non se ne trova più niente. Il rollback non è mai stato provato, e un
flag che doveva durare un mese è ancora nel codice due anni dopo, senza che nessuno sappia con certezza che cosa
succede quando lo si toglie. Questa skill scrive in un file le scelte, per esempio un canary o uno scambio
blue-green e il numero che lo ferma. Uno script segnala un flag che il codice legge e che nessuno ha dichiarato, uno
scaduto e un rollback provato l'ultima volta un anno fa.

## Casi d'uso

### Far uscire una versione rischiosa

- **Contesto:** la prossima versione cambia qualcosa che tutti usano, e un rilascio passato ha fermato il servizio.
- **Azione:** chiedi di decidere come farla uscire e di preparare quel che serve.
- **Risultato:** script che procedono a passi e si fermano al primo errore, un piano con orari, comandi e condizioni
  per proseguire, e un controllo che fallisce finché una persona non ha provato la via del ritorno.

### Ripulire i feature flag

- **Contesto:** i flag si accumulano, e nessuno sa quali servano ancora.
- **Azione:** chiedi di ripulirli e di evitare che si accumulino di nuovo.
- **Risultato:** i flag scaduti rimossi insieme al loro codice, una dichiarazione per quelli che ne erano privi, con il valore che hanno
  oggi, domande per chi ne è responsabile e un controllo per la CI.

### Capire come un rilascio raggiunge gli utenti

- **Contesto:** erediti un sistema, o si avvicina un periodo di punta.
- **Azione:** chiedi come esce una nuova versione e che cosa la ferma, oppure chiedi una review.
- **Risultato:** una descrizione che non giudica, o una review con gravità fisse, entrambe con `path:line`.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
On Tuesday we release 4.0 and the last bad version stopped everyone: decide how we get it out.
Clean up our feature flags and make sure they don't pile up again.
Review how our releases reach users.
How does a new version reach our users today, and what stops it?
```

Quando decide qualcosa, la skill copia il suo script nel progetto. Lancialo dalla radice del progetto, con
`--tailoring <path>` se il file di tailoring non è nel posto predefinito:

```sh
python3 .ops-skills/scripts/rollout.py flags
python3 .ops-skills/scripts/rollout.py expired
python3 .ops-skills/scripts/rollout.py release
```

Il primo `release` fallisce finché una persona non ha provato davvero il rollback: è il suo scopo. Lancia `flags` a
ogni modifica, gli altri due una volta alla settimana, mai come condizione per il merge.

## Ingressi e uscite

- **File di tailoring**: le scelte del progetto, in `.ops-skills/release-rollout.md` o nel percorso indicato dal suo
  `AGENTS.md` / `CLAUDE.md`. I valori che nessuno ha confermato sono elencati in `proposed`. I rilievi che c'erano
  già vanno in `known` e non fanno fallire; per un flag scaduto e per le regole di gravità alta serve anche una
  decisione accettata.
- **Modifiche**: script di rilascio, migrazioni non ancora rilasciate, codice che legge i flag, il loro registro, la CI.
- **[Controlli](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/release-rollout/references/checks.md)**, copiati nel progetto. Codici di uscita: 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Fallisce quando |
  |---|---|
  | `flags` | il codice legge un flag che nessuno ha dichiarato; niente legge un flag dichiarato; un flag non ha un responsabile o un tipo noto, oppure un flag temporaneo non ha una data |
  | `expired` | un flag temporaneo ha superato la sua data |
  | `release` | non è dichiarata alcuna strategia; un rilascio a passi non ha passi, nessuna persona che lo fermi, o ha un segnale senza il suo numero; il rollback manca, non è mai stato provato o è stato provato troppo tempo fa (180 giorni, se non dici diversamente) |

- **Piano di una versione**: scritto dove il progetto tiene i suoi documenti operativi.
- **Decisioni**: proposte al registro del progetto; se non ce n'è uno restano nel file di tailoring.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/release-rollout/references/rules.md) da `OPS-L1` a `OPS-L9`, gravità fisse e un blocco finale che uno
  script può leggere. Non scrive niente nel progetto.
- **Ricognizione**: un report a forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i controlli.
- Per `flags`, un registro che lo script possa leggere: un file YAML o JSON, oppure il file di tailoring stesso.

## Limiti

- Non rilascia niente e non tocca alcun server: il rilascio, la prova del rollback e la modifica di un flag in
  produzione sono compito di una persona.
- `release` confronta ciò che il file dichiara. Se gli script lo facciano davvero spetta alla review e alla prova.
- `flags` legge i comuni file sorgente di quindici linguaggi, test esclusi, e i nomi scritti come testo o come
  costanti, nel primo argomento delle funzioni che indichi. Ogni altra chiamata è un avviso da seguire a mano. Non
  interroga un servizio di feature flag, e non dice se il valore di un flag è giusto.

## Skill correlate

- **Si abbina a**: [`delivery`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/README.md): compila, approva e promuove la versione che questa skill mette davanti agli utenti.
- **Si abbina a**: [`observability`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/observability/README.md): definisce gli obiettivi e gli alert da cui si ricava il numero di arresto.
- **Si abbina a**: [`resilience`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/resilience/README.md): modifica i dati memorizzati a passi, così che la versione precedente continui a funzionare.
