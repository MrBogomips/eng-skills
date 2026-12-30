---
title: "Skill performance-engineering: velocità"
description: "Decide quanto deve essere veloce ciascuna cosa, la misura sotto il carico del momento di punta e la rende più veloce una modifica dimostrata alla volta."
source: "plugins/ops-skills/skills/performance-engineering/README.md"
sourceHash: "sha256:17990bfed8dfefa065aad4d96dbc9924034d7cb71fb7051bd48f8e0d5e5e5a43"
---

Decide quanto deve essere veloce ciascuna cosa, la misura sotto il carico del momento di punta e la rende più veloce una
modifica dimostrata alla volta. Un solo script misura, confronta due versioni e controlla i limiti prima di un rilascio;
se il progetto ha già uno strumento di misura, resta quello. Può anche rivedere ciò che c'è secondo regole fisse, o
descriverlo senza giudicare.

## Perché

Quando gli si chiede di velocizzare qualcosa, un modello trova la query lenta e dimostra il guadagno, con un programma
che scrive sul momento e poi butta via. La modifica successiva riparte da zero, nessuno ha scritto quale velocità basta,
e una brutta nottata su un server carico fa partire la caccia a un rallentamento che non c'è mai stato. Questa skill
scrive i limiti in un solo file, misura tutto con lo stesso script e dice quando una differenza è solo rumore.

## Casi d'uso

### Rendere qualcosa più veloce

- **Contesto:** chi usa una schermata dice che è lenta.
- **Azione:** chiedi di renderla veloce.
- **Risultato:** una misura prima e dopo, con la dispersione e il numero di run, una modifica alla volta, le stesse
  risposte di prima, e un obiettivo che resta.

### Distinguere un rallentamento dal rumore

- **Contesto:** il numero di stanotte è peggiore di quello precedente.
- **Azione:** chiedi di capire perché.
- **Risultato:** se i numeri mostrano davvero un rallentamento, e che cosa lo chiarirebbe, prima che qualcuno tocchi il
  codice.

### Dire quanto deve essere veloce

- **Contesto:** nessuno ha mai scritto un limite, e il periodo intenso è vicino.
- **Azione:** chiedi di scriverlo in modo che si possa controllare prima di ogni rilascio.
- **Risultato:** obiettivi con percentile, limite, carico e ambiente, segnati come proposti finché qualcuno non li
  conferma, e i comandi che li controllano.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
The map takes forever to draw. Make it fast.
Is the new version of the import slower than the old one?
Set the response times our drivers can count on, and a way to test them.
Review how we measure performance.
```

La skill tiene lo strumento con cui il progetto misura già, per esempio un generatore di carico, e ne scrive i risultati
nel formato dei campioni. Se non c'è, copia il suo script nel progetto. Non copia nulla quando chiedi soltanto se
qualcosa è più lento, o quando indichi la causa e chiedi solo quella riparazione. Esegui lo script dalla radice del
progetto, con `--tailoring <path>` se il file delle impostazioni non è nella posizione predefinita:

```sh
python3 .ops-skills/scripts/performance.py objectives
python3 .ops-skills/scripts/performance.py measure old.csv     # with the last version running
python3 .ops-skills/scripts/performance.py measure new.csv     # with the new one
python3 .ops-skills/scripts/performance.py limits new.csv
python3 .ops-skills/scripts/performance.py compare old.csv new.csv
```

Esegui gli ultimi quattro prima di un rilascio, su una macchina scarica con il sistema e i suoi dati, e con entrambe le
versioni nello stesso giorno.

Le parole che usa: percentile 95 a 800 ms significa che 95 risposte su 100 arrivano entro 800 ms. Un run è una serie di
richieste, e la mediana è quello che sta in mezzo fra i run. La dispersione è data dal run più basso e da quello più
alto.

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/performance-engineering.md`, o del percorso indicato
dall'`AGENTS.md` / `CLAUDE.md` del progetto. La skill crea il file quando fissa gli obiettivi o cerca che cosa è lento.
Il confronto di due versioni, la riparazione di una causa che indichi tu, una review o una descrizione non lo creano. Il
file è committato con il progetto.

| Chiave | Che cosa imposta |
|---|---|
| `base_url`, `hosts` | l'indirizzo che `measure` chiama, e le altre macchine che può chiamare; non elencare mai la produzione |
| `objectives` | per ogni cosa che le persone aspettano: percentile, limite, carico e ambiente, e i percorsi e le richieste da inviare |
| `proposed` | i valori che nessuno ha confermato |
| `known` | i rilievi che c'erano già: vengono stampati, ma solo quelli nuovi fanno fallire; per un limite superato o per un rallentamento serve anche una decisione accettata |

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata sul percorso assoluto di una cartella, ogni esecuzione della
skill e del suo script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Ingressi e uscite

- **File delle impostazioni**: `.ops-skills/performance-engineering.md`, scritto dalla skill, vedi
  [Configurazione](#configuration).
- **Script**: `.ops-skills/scripts/performance.py`, copiato quando il progetto non ha uno strumento di misura.
- **Campioni**: file CSV con `name,run,ms`, che possono scrivere anche altri strumenti. Non se ne fa il commit.
- **[Comandi](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/performance-engineering/references/checks.md)**. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Comando | Che cosa fa | Fallisce quando |
  |---|---|---|
  | `objectives` | legge gli obiettivi | a uno manca il percentile, il limite, il carico o l'ambiente, oppure non ce n'è nessuno |
  | `measure` | invia le richieste e scrive i tempi in un file | mai: esce con 2 per un errore, un redirect o una risposta troppo piccola |
  | `limits` | confronta i campioni con i limiti | la mediana dei run supera il limite |
  | `compare` | confronta i campioni di due versioni | la seconda è più lenta, con uno scarto maggiore della variazione dei suoi run e del 5% o più |

- **Modifiche**: il codice lento, un passo alla volta, e i passi di rilascio del progetto, con i comandi da eseguire.
- **Decisioni**: proposte al registro del progetto; se non c'è, restano nel file delle impostazioni.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/performance-engineering/references/rules.md) da `OPS-P1` a `OPS-P8`, gravità fisse e un blocco finale che uno
  script può leggere. Non scrive nulla nel progetto e non mette nulla sotto carico.
- **Ricognizione**: un report in forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per lo script.
- Facoltativa: la skill `adr` di `eng-skills`, per registrare le decisioni.
- Per `measure`, il sistema in funzione sulla tua macchina o su un sistema di test che indichi tu.

## Limiti

- Rifiuta le altre macchine se non le elenchi, e non può sapere che un indirizzo locale porta alla produzione.
- Si occupa di tempo. Memoria e costo entrano solo quando sono la causa di un'attesa.
- `measure` invia richieste GET senza autenticarsi. Tutto il resto si cronometra con un altro strumento, nello stesso
  formato di file.
- `limits` e `compare` hanno bisogno di cinque run. Con meno dicono che non si può dire nulla.
- «No difference shown» (nessuna differenza dimostrata) non significa che non ce ne sia: per una piccola servono più
  run o una macchina più scarica.
- Non copre la velocità delle pagine dei siti pubblici né il tempo che impiega una pipeline.

## Skill correlate

- **Si affianca a**: [`observability`](/eng-skills/ops-skills/skills/observability/): raccoglie ciò che succede in produzione e fissa gli obiettivi che si tengono d'occhio lì.
- **Si affianca a**: [`release-rollout`](/eng-skills/ops-skills/skills/release-rollout/): porta una versione agli utenti per passi, una volta che rispetta i suoi limiti.
- **Si affianca a**: [`resilience`](/eng-skills/ops-skills/skills/resilience/): fissa i limiti di tempo sulle chiamate.
- **Alternativa**: [`delivery`](/eng-skills/ops-skills/skills/delivery/): per una pipeline lenta.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le scelte come decisioni, quando `eng-skills` è installato.
- **Revisore**: [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede obiettivi e misure, in sola lettura, e non mette nulla sotto carico.
