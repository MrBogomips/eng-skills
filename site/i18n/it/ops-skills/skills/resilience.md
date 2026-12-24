---
title: "Skill resilience: guasti e backup"
description: "Registra cosa fa il sistema senza ogni dipendenza e come i dati si copiano, ripristinano e cancellano, e segnala lacune e ripristini troppo vecchi."
source: "plugins/ops-skills/skills/resilience/README.md"
sourceHash: "sha256:3d94ec398a2132b3d7a79974649e92c129ba5ca9f5153f562f8b9a50a0594142"
---

Ripara e previene i disservizi, definisce backup, ripristini e tempi di conservazione dei dati, e lascia due controlli
che confrontano il progetto con ciò che è stato deciso. Può anche fare la review di ciò che c'è rispetto a regole
fisse, o descriverlo senza giudicarlo.

## Perché

Dopo un disservizio, la chiamata che è fallita riceve un limite di tempo, e quella accanto, con lo stesso difetto,
resta com'era. Il backup gira ogni notte, e nessuno sa se si possa ripristinare, né quanto ci voglia. Questa skill
scrive entrambe le cose in un file: che cosa provoca agli utenti ogni dipendenza quando si ferma, e che cosa fa le copie di
ciascun tipo di dato. Uno script segnala una nuova chiamata in codice C# o Java che nessuna voce copre, e un
ripristino provato l'ultima volta un anno fa.

## Casi d'uso

### Prevenire il prossimo disservizio

- **Contesto:** un servizio che il sistema chiama era fuori uso, e tutto si è fermato con lui.
- **Azione:** chiedi di fare in modo che non succeda di nuovo.
- **Risultato:** il codice riparato, con test che rendono la dipendenza lenta o guasta, e per ogni altra dipendenza
  una voce che dice che cosa succede quando si ferma.

### Decidere come proteggere i dati

- **Contesto:** un backup esiste, e nessuno lo ha mai usato.
- **Azione:** chiedi di decidere backup, ripristini e per quanto tempo conservare i dati.
- **Risultato:** gli script e i passi per ripristinare, le cifre in un file, e un controllo che fallisce finché non è
  stata ripristinata una copia vera, e di nuovo quando quel ripristino invecchia.

### Vedere che cosa succede quando qualcosa si ferma

- **Contesto:** erediti un sistema, e nessuno sa come si guasta.
- **Azione:** chiedi che cosa succede quando ciascuna dipendenza smette di rispondere.
- **Risultato:** un report a forma fissa, con `path:line`, che descrive e non giudica.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
The payment service was down and our site stopped: make sure it doesn't happen again.
Decide our backups, how we restore and how long we keep data.
Review how this system copes with failures.
What happens when each of our dependencies stops answering?
```

Quando qualcosa cambia, la skill copia il suo script nel progetto. Lancialo dalla radice del progetto, con
`--tailoring <path>` se il file di tailoring non è nel posto predefinito:

```sh
python3 .ops-skills/scripts/resilience.py dependencies
python3 .ops-skills/scripts/resilience.py data
```

## Ingressi e uscite

- **File di tailoring**: `.ops-skills/resilience.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto: servizi, dipendenze, dati, ripristini eseguiti. Ciò che non è deciso è `open`, fino a una data: il
  controllo passa con un avviso, e quella parte non è verificata. I rilievi che c'erano già vanno in `known`: fanno
  fallire solo quelli nuovi.
- **[Controlli](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/resilience/references/checks.md)**, copiati nel progetto. Codici di uscita: 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Fallisce quando |
  |---|---|
  | `dependencies` | un file chiama verso l'esterno e nessuna voce lo copre; a una voce mancano il limite di tempo, ciò che rende innocuo un nuovo tentativo, l'effetto sugli utenti o un test; una voce aperta ha superato la sua data |
  | `data` | le copie sono più rade della perdita accettata, o restano accanto all'originale; nessuno viene avvisato quando una fallisce; nessuna copia vera è stata ripristinata di recente, nei tempi; niente cancella i dati entro il loro termine, o restano più a lungo nelle copie |

- **Decisioni**: proposte al registro del progetto; se non ce n'è uno restano nel file di tailoring.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/resilience/references/rules.md) da `OPS-R1` a `OPS-R12`, gravità fisse e
  un blocco finale che uno script può leggere. Non scrive niente nel progetto.
- **Ricognizione**: un report a forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i controlli.

## Limiti

- I controlli confrontano ciò che il file dichiara. Se il codice applichi un limite di tempo, o se una copia sia
  completa, spetta ai test, alla review e al ripristino stesso.
- `dependencies` riconosce i client più comuni in C# e Java. Gli altri stack si elencano a mano, e non si accorge di
  un secondo servizio chiamato da un file che una voce copre già.
- `data` non trova i dati che nessuna voce nomina.
- Non tocca server né account cloud: installare gli script ed eseguire il primo ripristino vero sono compito di una
  persona.
- Non dice quali dati sono personali, né se un termine rispetta una legge.
