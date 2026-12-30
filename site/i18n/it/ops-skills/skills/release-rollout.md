---
title: "Skill release-rollout: rilasci e flag"
description: "Decide chi riceve per primo una nuova versione, che cosa la ferma e come la si ritira, e tiene in ordine i feature flag."
source: "plugins/ops-skills/skills/release-rollout/README.md"
sourceHash: "sha256:2e770a46cd585063286543a9b85b1e466a72d64fe96ffa111b178f8047e464c2"
---

Decide chi riceve per primo una nuova versione, che cosa la ferma e come la si ritira, e tiene in ordine i feature flag.
Lascia uno script con tre controlli: uno confronta i flag con il codice, due si accorgono di ciò che il tempo rende
superato. Può anche rivedere ciò che c'è secondo regole fisse, o descriverlo senza giudicare. Prepara i rilasci e non ne
esegue mai uno.

## Perché

Dopo un rilascio andato male, il successivo si pianifica con cura: prima un solo server, un numero da tenere d'occhio,
un ritorno alla versione precedente rimesso a posto. Al rilascio dopo non se ne trova più niente. Il ritorno alla
versione precedente non è mai stato provato, e un flag che doveva durare un mese è ancora nel codice due anni dopo,
senza che nessuno sappia con certezza che cosa succede quando lo si toglie. Questa skill scrive in un file le scelte,
per esempio un canary o uno scambio blue-green e il numero che lo ferma. Uno script si accorge di un flag che il codice
legge e che nessuno ha dichiarato, di uno che ha superato la sua data, e di un ritorno alla versione precedente provato
l'ultima volta un anno fa.

## Casi d'uso

### Far uscire una versione rischiosa

- **Contesto:** la prossima versione cambia qualcosa che tutti usano, e un rilascio passato ha fermato il servizio.
- **Azione:** chiedi di decidere come farla uscire e di preparare ciò che serve.
- **Risultato:** script che procedono per passi e si fermano a un errore, un piano con orari, comandi e condizioni per
  proseguire, e un controllo che fallisce finché una persona non ha provato la via del ritorno.

### Ripulire i feature flag

- **Contesto:** i flag si accumulano, e nessuno sa quali servono ancora.
- **Azione:** chiedi di ripulirli e di fare in modo che non si accumulino di nuovo.
- **Risultato:** i flag scaduti rimossi insieme al loro codice, quelli che nessuno aveva dichiarato, dichiarati con il
  valore che hanno oggi, domande per i loro responsabili, e un controllo per la CI.

### Vedere come un rilascio raggiunge gli utenti

- **Contesto:** erediti un sistema, o si avvicina un periodo intenso.
- **Azione:** chiedi come esce una nuova versione e che cosa la ferma, oppure chiedi una review.
- **Risultato:** una descrizione che non giudica, o una review con gravità fisse, entrambe con `path:line`.

## Come funziona

Un rilascio esce nel modo che il progetto ha scelto, e ogni modo ha i suoi passi. In tutti, qualcuno ha provato la via
del ritorno; in tutti tranne `direct`, un segnale che supera il suo numero ferma il rilascio, e torna la versione
precedente.

- **`direct`**: tutti insieme.
- **`gradual`**: un server alla volta, o un gruppo alla volta.
- **`canary`**: una piccola parte, confrontata con il resto prima di proseguire.
- **`blue-green`**: un secondo gruppo di server, poi lo scambio.

```mermaid
flowchart LR
  accTitle: Come esce una versione, e come torna indietro
  accDescr: Una nuova versione raggiunge gli utenti in uno di quattro modi. Direct la dà a tutti gli utenti insieme. Gradual, canary e blue-green proseguono solo finché i segnali tengono; quando uno supera il suo numero, torna la versione precedente.
  v[nuova versione] --> d[direct]
  v --> g[gradual]
  v --> c[canary]
  v --> b[blue-green]
  d --> all[tutti gli utenti]
  g --> q{segnali ok?}
  c --> q
  b --> q
  q -->|sì| all
  q -->|no| back[versione precedente]
%% ink1: all
%% ink3: back
```

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
On Tuesday we release 4.0 and the last bad version stopped everyone: decide how we get it out.
Clean up our feature flags and make sure they don't pile up again.
Review how our releases reach users.
How does a new version reach our users today, and what stops it?
```

Quando decide qualcosa, la skill copia il suo script nel progetto. Eseguilo dalla radice del progetto, con
`--tailoring <path>` se il file delle impostazioni non è nella posizione predefinita:

```sh
python3 .ops-skills/scripts/rollout.py flags
python3 .ops-skills/scripts/rollout.py expired
python3 .ops-skills/scripts/rollout.py release
```

La skill aggiunge alla CI i controlli di ciò che hai chiesto: `flags` ed `expired` per i flag, `release` per un
rilascio, tutti e tre per entrambi. Il primo `release` fallisce finché una persona non ha provato davvero il ritorno
alla versione precedente: serve proprio a questo. Esegui `flags` a ogni modifica, gli altri due una volta alla
settimana, mai come condizione per il merge.

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/release-rollout.md`, o del percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto. La skill crea il file quando decide un rilascio o cambia i flag, e scrive solo quella parte.
Una review o una descrizione non lo creano. Il file è committato con il progetto.

| Chiave | Che cosa imposta |
|---|---|
| `strategy`, `steps` | come una versione raggiunge gli utenti: `direct`, `gradual`, `canary` o `blue-green`; chi la riceve, in ordine, e quanto dura ogni passo |
| `decides`, `stop` | il ruolo che ferma un rilascio, e ogni segnale con il numero che lo ferma |
| `way_back` | lo script che rimette la versione precedente, perché i dati lo permettono, e quando è stato provato l'ultima volta |
| `try_every_days` | l'età oltre la quale quella prova è troppo vecchia; 180 se manca |
| `flags` | il registro dei flag, i nomi dei suoi campi, le cartelle del codice e le funzioni che leggono un flag; `none` quando non ci sono flag |
| `proposed` | le chiavi i cui valori nessuno ha confermato |
| `known` | i rilievi che c'erano già: vengono stampati, ma solo quelli nuovi fanno fallire; per un flag scaduto e per le regole di gravità alta serve anche una decisione accettata |

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata sul percorso assoluto di una cartella, ogni esecuzione della
skill e del suo script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Ingressi e uscite

- **File delle impostazioni**: `.ops-skills/release-rollout.md`, scritto dalla skill, vedi
  [Configurazione](#configuration).
- **Modifiche**: script di rilascio, migrazioni non ancora rilasciate, codice che legge i flag, il loro registro, la CI.
- **Script dei controlli**: `.ops-skills/scripts/rollout.py`, copiato dalla skill. Quando il progetto ha
  `.ops-skills/delivery.md`, il job di `flags` si dichiara lì, tra i suoi `gates`.
- **[Controlli](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/release-rollout/references/checks.md)**. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Fallisce quando |
  |---|---|
  | `flags` | il codice legge un flag che nessuno ha dichiarato; niente legge un flag dichiarato; un flag non ha un responsabile o un tipo noto, oppure un flag temporaneo non ha una data |
  | `expired` | un flag temporaneo ha superato la sua data |
  | `release` | non è dichiarata alcuna strategia; un rilascio a passi non ha passi, non ha una persona che lo ferma, o ha un segnale senza il suo numero; il ritorno alla versione precedente manca, non è mai stato provato, o è stato provato troppo tempo fa (180 giorni, se non dici diversamente) |

- **Piano di una versione**: scritto dove il progetto tiene i suoi documenti operativi.
- **Decisioni**: proposte al registro del progetto; se non c'è, restano nel file delle impostazioni.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/release-rollout/references/rules.md) da `OPS-L1` a `OPS-L9`, gravità fisse e un blocco finale che uno
  script può leggere. Non scrive nulla nel progetto.
- **Ricognizione**: un report in forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i controlli.
- Per `flags`, un registro che lo script può leggere: un file YAML o JSON, oppure il file delle impostazioni stesso.

## Limiti

- Non rilascia nulla e non tocca alcun server: il rilascio, la prova del ritorno alla versione precedente e la modifica
  di un flag in produzione sono compito di una persona.
- `release` confronta ciò che il file dichiara. Se gli script lo fanno davvero lo dicono la review e la prova.
- `flags` legge i comuni file sorgente di sedici linguaggi, test esclusi, e i nomi scritti come testo o come costanti,
  nel primo argomento delle funzioni che indichi. Ogni altra chiamata è un avviso da seguire a mano. Non interroga un
  servizio di flag, e non dice se il valore di un flag è giusto.

## Skill correlate

- **Si affianca a**: [`delivery`](/eng-skills/ops-skills/skills/delivery/): fa la build, approva e promuove la versione che questa skill porta davanti agli utenti.
- **Si affianca a**: [`observability`](/eng-skills/ops-skills/skills/observability/): definisce gli obiettivi e gli allarmi da cui si prende un numero di arresto.
- **Si affianca a**: [`resilience`](/eng-skills/ops-skills/skills/resilience/): cambia i dati salvati per passi, così che la versione precedente continui a funzionare.
- **Si affianca a**: [`incident-readiness`](/eng-skills/ops-skills/skills/incident-readiness/): scrive i runbook, che rimandano ai passi di ritorno alla versione precedente preparati qui.
- **Si affianca a**: [`performance-engineering`](/eng-skills/ops-skills/skills/performance-engineering/): controlla i limiti di una versione prima che esca.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le scelte come decisioni, quando `eng-skills` è installato.
- **Revisore**: [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede come i rilasci raggiungono gli utenti, la via del ritorno e i flag, in sola lettura.
