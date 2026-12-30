---
title: "Skill resilience: guasti e backup"
description: "Ripara e previene i disservizi, definisce backup, ripristini e conservazione dei dati, e cambia i dati salvati per passi da cui si può tornare indietro."
source: "plugins/ops-skills/skills/resilience/README.md"
sourceHash: "sha256:235488b12fb17b4d39dd75abc7a4d0f257c8eab4eaa8e8ada1bdd1e875062752"
---

Ripara e previene i disservizi, definisce backup, ripristini e per quanto tempo si conservano i dati, e cambia i dati
salvati per passi da cui si può tornare indietro. Uno script con due controlli confronta il progetto con ciò che è stato
deciso. Può anche rivedere ciò che c'è secondo regole fisse, o descriverlo senza giudicare.

## Perché

Dopo un disservizio, la chiamata che è fallita riceve un limite di tempo, e quella accanto, con lo stesso difetto,
resta com'era. Il backup gira ogni notte, e nessuno sa se si può ripristinare, né quanto ci vuole. Questa skill scrive
entrambe le cose in un file: che cosa fa agli utenti ogni dipendenza quando si ferma, e che cosa fa le copie di ciascun
tipo di dato. Uno script si accorge di una nuova chiamata nel codice C# o Java che nessuna voce copre, e di un
ripristino provato l'ultima volta un anno fa.

## Casi d'uso

### Prevenire il prossimo disservizio

- **Contesto:** un servizio che il sistema chiama era fuori uso, e tutto si è fermato con lui.
- **Azione:** chiedi di fare in modo che non succeda di nuovo.
- **Risultato:** il codice riparato, con test che rendono la dipendenza lenta o guasta, e per ogni altra dipendenza una
  voce che dice che cosa succede quando si ferma.

### Decidere come proteggere i dati

- **Contesto:** un backup esiste, e nessuno lo ha mai usato.
- **Azione:** chiedi di decidere backup, ripristini e per quanto tempo conservare i dati.
- **Risultato:** gli script e i passi per ripristinare, le cifre in un file, e un controllo che fallisce finché non è
  stata ripristinata una copia vera, e di nuovo quando quel ripristino invecchia. La cancellazione che non si può
  annullare viene consegnata spenta, con una prova a vuoto, finché una persona non la avvia.

### Cambiare i dati salvati

- **Contesto:** una migrazione cambia dati che la versione in funzione usa.
- **Azione:** chiedi di cambiare o di migrare i dati.
- **Risultato:** una modifica che prima aggiunge e toglie solo in un rilascio successivo, così che ci si possa fermare a
  metà e tornare indietro.

### Vedere che cosa succede quando qualcosa si ferma

- **Contesto:** erediti un sistema, e nessuno sa come si guasta.
- **Azione:** chiedi che cosa succede quando ciascuna dipendenza smette di rispondere.
- **Risultato:** un report in forma fissa, con `path:line`, che descrive e non giudica.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
The payment service was down and our site stopped: make sure it doesn't happen again.
Decide our backups, how we restore and how long we keep data.
We have to convert the amounts already stored: make sure we can stop halfway and go back.
Review how this system copes with failures.
What happens when each of our dependencies stops answering?
```

Quando qualcosa cambia, la skill copia il suo script nel progetto. Eseguilo dalla radice del progetto, con
`--tailoring <path>` se il file delle impostazioni non è nella posizione predefinita:

```sh
python3 .ops-skills/scripts/resilience.py dependencies
python3 .ops-skills/scripts/resilience.py data
```

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/resilience.md`, o del percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto. La skill crea il file quando lavora sulle dipendenze o sui dati, e scrive solo quella parte.
Una review o una descrizione non lo creano. Il file è committato con il progetto.

| Chiave | Che cosa imposta |
|---|---|
| `services` | ogni servizio, la sua cartella e il suo stack |
| `mechanism` | dove si applicano i limiti di tempo e i nuovi tentativi: librerie, un service mesh o da nessuna parte |
| `dependencies` | per ogni cosa che un servizio aspetta: il codice che la chiama, il limite di tempo, i nuovi tentativi, che cosa ricevono gli utenti quando manca, il test |
| `data` | per ogni tipo di dato: la perdita e il tempo accettati, che cosa lo copia, per quanto tempo si conserva, che cosa lo cancella e da quando |
| `restore_steps`, `restores` | i passi scritti, e i ripristini di una copia vera con ciò che è stato misurato |
| `restore_every_days` | l'età oltre la quale un ripristino è troppo vecchio; 90 se manca |
| `known` | i rilievi che c'erano già: vengono stampati, ma solo quelli nuovi fanno fallire; per un ripristino che manca o è vecchio, e per una voce aperta che ha superato la sua data, serve anche una decisione accettata |

Una voce non decisa è `open`, fino alla sua data `decide_by`: il controllo passa con un avviso, e quella parte non è
verificata. Le cifre che nessuno ha confermato sono elencate nel `proposed` della voce.

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata sul percorso assoluto di una cartella, ogni esecuzione della
skill e del suo script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Ingressi e uscite

- **File delle impostazioni**: `.ops-skills/resilience.md`, scritto dalla skill, vedi [Configurazione](#configuration).
- **Modifiche**: il codice che chiama le dipendenze, con i suoi test; gli script che copiano, ripristinano e cancellano
  i dati; le migrazioni.
- **Passi per ripristinare**: un documento dove il progetto tiene i suoi documenti, o accanto agli script, indicato in
  `restore_steps`.
- **Script dei controlli**: `.ops-skills/scripts/resilience.py`, copiato dalla skill. Alla CI vanno i controlli di ciò
  che hai chiesto, `dependencies` o `data`; quando il progetto ha `.ops-skills/delivery.md`, il job di `dependencies`
  si dichiara lì, tra i suoi `gates`. Esegui `data` una volta alla settimana, mai come condizione per il merge.
- **[Controlli](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/resilience/references/checks.md)**: exit 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Fallisce quando |
  |---|---|
  | `dependencies` | un file chiama verso l'esterno e nessuna voce lo copre; a una voce manca il limite di tempo, ciò che rende innocuo un nuovo tentativo, l'effetto sugli utenti o un test; una voce aperta ha superato la sua data |
  | `data` | le copie sono meno frequenti di quanto richiede la perdita accettata, o restano accanto all'originale; nessuno viene a saperlo quando una fallisce; nessuna copia vera è stata ripristinata di recente ed entro il tempo accettato; nulla cancella i dati al loro termine, o restano più a lungo nelle copie |

- **Decisioni**: proposte al registro del progetto; se non c'è, restano nel file delle impostazioni.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/resilience/references/rules.md) da `OPS-R1` a `OPS-R12`, gravità fisse e
  un blocco finale che uno script può leggere. Non scrive nulla nel progetto.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per i controlli.

## Limiti

- I controlli confrontano ciò che il file dichiara. Se il codice applica un limite di tempo, o se una copia è completa,
  lo dicono i test, la review e il ripristino stesso.
- `dependencies` riconosce i client più comuni in C# e Java. Gli altri stack si elencano a mano, e non si accorge di un
  secondo servizio chiamato da un file che una voce copre già.
- `data` non trova i dati che nessuna voce nomina.
- Non tocca server né account cloud: installare gli script e fare il primo ripristino vero sono compito di una persona.
- Non dice quali dati sono personali, né se un tempo rispetta una legge: questo viene dalla classificazione dei dati del
  progetto, o dal censimento di [`data-protection`](/eng-skills/sec-skills/skills/data-protection/), quando c'è.

## Skill correlate

- **Si affianca a**: [`release-rollout`](/eng-skills/ops-skills/skills/release-rollout/): porta una versione agli utenti per passi, e lascia le modifiche ai dati salvati alla regola di questa skill.
- **Si affianca a**: [`incident-readiness`](/eng-skills/ops-skills/skills/incident-readiness/): scrive i runbook, che rimandano ai passi per ripristinare.
- **Si affianca a**: [`observability`](/eng-skills/ops-skills/skills/observability/): definisce i log, per quanto tempo si conservano, e gli allarmi.
- **Si affianca a**: [`environments`](/eng-skills/ops-skills/skills/environments/): decide dove gira il sistema.
- **Si affianca a**: [`performance-engineering`](/eng-skills/ops-skills/skills/performance-engineering/): fissa quanto devono essere veloci le cose; i limiti di tempo sulle chiamate si fissano qui.
- **Si affianca a**: [`delivery`](/eng-skills/ops-skills/skills/delivery/): decide quali modifiche eseguono i controlli e quali job bloccano un merge.
- **Alternativa**: [`safe-migration`](/eng-skills/skills/safe-migration/): quando altri usano ancora la colonna, la tabella o l'operazione che cambi. Pianifica le fasi, con un responsabile e una data per la rimozione. Qui una modifica ai dati salvati si fa in modo che ci si possa fermare a metà e tornare indietro.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le scelte come decisioni, quando `eng-skills` è installato.
- **Si affianca a**: [`data-protection`](/eng-skills/sec-skills/skills/data-protection/), di `sec-skills`: il suo censimento dice quali dati sono personali e per quanto tempo si possono tenere.
- **Si affianca a**: [`integration-design`](/eng-skills/skills/integration-design/), di `eng-skills`: decide come si spostano i dati fra le parti; i limiti di tempo e i nuovi tentativi di una chiamata si fissano qui.
- **Revisore**: [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede guasti, copie, ripristini e cancellazione, in sola lettura.
