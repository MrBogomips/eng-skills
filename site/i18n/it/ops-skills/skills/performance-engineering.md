---
title: "Skill performance-engineering: velocità"
description: "Decide quanto deve essere veloce un sistema, lo misura sotto carico reale e lo velocizza con prove: uno script misura e distingue i cali dal rumore."
source: "plugins/ops-skills/skills/performance-engineering/README.md"
sourceHash: "sha256:ffbe01dc6ff633cbe6ebf958967020e49952dd50b4399b77d29e44713a39c0ce"
---

Decide quanto deve essere veloce ciascuna cosa, la misura sotto il carico del momento di punta e la rende più veloce una
modifica dimostrata alla volta. Lascia un unico script che misura, confronta due versioni e controlla i limiti prima di un
rilascio. Può anche fare la review di ciò che esiste secondo regole fisse, o descriverlo senza giudicare.

## Perché

Quando gli si chiede di velocizzare qualcosa, un modello trova la query lenta e dimostra il guadagno, con un programma che
scrive sul momento e poi butta via. La modifica successiva riparte da zero, nessuno ha scritto quale velocità sia
sufficiente, e una brutta nottata su un server carico fa partire la caccia a un rallentamento che non c'è mai stato. Questa
skill scrive i limiti in un file, misura tutto con lo stesso script e dice quando una differenza è solo rumore.

## Casi d'uso

### Rendere qualcosa più veloce

- **Contesto:** chi usa una schermata dice che è lenta.
- **Azione:** chiedi di renderla veloce.
- **Risultato:** una misura prima e dopo, con la dispersione e il numero di run, una modifica alla volta, le stesse risposte
  di prima, e un obiettivo che resta.

### Distinguere un rallentamento dal rumore

- **Contesto:** il numero di stanotte è peggiore di quello precedente.
- **Azione:** chiedi di capire perché.
- **Risultato:** se i numeri mostrano davvero un rallentamento, e che cosa lo chiarirebbe, prima che qualcuno tocchi il
  codice.

### Dire quanto deve essere veloce

- **Contesto:** nessuno ha mai scritto un limite, e il periodo intenso è vicino.
- **Azione:** chiedi di scriverlo in modo che si possa controllare prima di ogni rilascio.
- **Risultato:** obiettivi con percentile, limite, carico e ambiente, segnati come proposti finché qualcuno non li conferma,
  e i comandi che li controllano.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
The map takes forever to draw. Make it fast.
Is the new version of the import slower than the old one?
Set the response times our drivers can count on, and a way to test them.
Review how we measure performance.
```

Quando cambia qualcosa, la skill copia il suo script nel progetto. Eseguilo dalla radice del progetto, con
`--tailoring <path>` se il file di tailoring non è nella posizione predefinita:

```sh
python3 .ops-skills/scripts/performance.py objectives
python3 .ops-skills/scripts/performance.py measure old.csv     # with the last version running
python3 .ops-skills/scripts/performance.py measure new.csv     # with the new one
python3 .ops-skills/scripts/performance.py limits new.csv
python3 .ops-skills/scripts/performance.py compare old.csv new.csv
```

Esegui gli ultimi quattro prima di un rilascio, su una macchina scarica con il sistema e i suoi dati, con entrambe le
versioni nello stesso giorno.

Le parole che usa: percentile 95 a 800 ms significa che 95 risposte su 100 arrivano entro 800 ms. Un run è una serie di
richieste, e la mediana è quello centrale tra i run. La dispersione è il più basso e il più alto.

## Ingressi e uscite

- **File di tailoring**: gli obiettivi e l'indirizzo da misurare, in `.ops-skills/performance-engineering.md` o nel percorso
  indicato dall'`AGENTS.md` / `CLAUDE.md` del progetto. I valori che nessuno ha confermato sono elencati in `proposed`.
- **Campioni**: file CSV con `name,run,ms`, che possono scrivere anche altri strumenti.
- **[Comandi](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/performance-engineering/references/checks.md)**. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Comando | Che cosa fa | Fallisce quando |
  |---|---|---|
  | `objectives` | legge gli obiettivi | a uno manca il percentile, il limite, il carico o l'ambiente, oppure non ce n'è nessuno |
  | `measure` | invia le richieste e scrive i tempi in un file | mai: esce con 2 in caso di errore, di redirect o di una risposta troppo piccola |
  | `limits` | confronta i campioni con i limiti | la mediana dei run supera il limite |
  | `compare` | confronta i campioni di due versioni | la seconda è più lenta di quanto variano i suoi run, e del 5% o più |

- **Modifiche**: il codice lento, un passo alla volta.
- **Decisioni**: proposte al registro del progetto; senza un registro restano nel file di tailoring.
- **Review**: rilievi secondo le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/performance-engineering/references/rules.md) da `OPS-P1` a `OPS-P8`, gravità fisse e un blocco finale
  leggibile da uno script. Non scrive nulla nel progetto e non mette carico su nulla.
- **Ricognizione**: un report a forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e PyYAML per lo script.
- Facoltativa: la skill `adr` di `eng-skills`, per registrare le decisioni.
- Per `measure`, il sistema in esecuzione sulla tua macchina o su un sistema di test che indichi tu.

## Limiti

- Rifiuta le altre macchine se non le elenchi, e non può capire che un indirizzo locale porta alla produzione.
- Si occupa di tempo. Memoria e costo entrano in gioco solo quando sono la causa di un'attesa.
- `measure` invia richieste GET senza autenticarsi. Tutto il resto si cronometra con un altro strumento, nello stesso
  formato di file.
- `limits` e `compare` richiedono cinque run. Con meno dicono che non si può concludere nulla.
- "Nessuna differenza dimostrata" non significa che non ce ne sia: per una piccola servono più run o una macchina più
  scarica.
- Non copre la velocità delle pagine dei siti pubblici né il tempo impiegato da una pipeline.

## Skill correlate

- **Si abbina a**: [`observability`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/observability/README.md): raccoglie ciò che succede in produzione e definisce gli obiettivi osservati lì.
- **Si abbina a**: [`release-rollout`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/release-rollout/README.md): porta una versione agli utenti per gradi quando rispetta i suoi limiti.
- **Alternativa**: [`delivery`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/README.md): per una pipeline lenta.
