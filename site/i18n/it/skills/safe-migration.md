---
title: "Skill safe-migration: modifiche senza fermi"
description: "Pianifica come cambiare o rimuovere ciò che altri usano, a sistema acceso, con responsabile e scadenza, e blocca in CI rimozioni non previste."
source: "plugins/eng-skills/skills/safe-migration/README.md"
sourceHash: "sha256:16825077b14defae53f66bd574604478b9ac8ca835ba601c1a146000782545a5"
---

Modifica ciò che altri usano senza fermarli: un piano per ogni modifica dice chi usa la vecchia forma, che cosa porta
ogni fase, come si torna indietro, e chi rimuove la vecchia forma ed entro quando. Un controllo in CI rifiuta una
migrazione che rimuove qualcosa di cui nessun piano parla.

## Perché

Aggiungere la nuova forma accanto alla vecchia è la parte che di solito riesce. La fine no: la rimozione resta affidata
a una nota senza data e senza responsabile, così la vecchia forma rimane per anni, oppure qualcuno la elimina mentre un
altro team la legge ancora. Questa skill mette per iscritto la fine il primo giorno, e lascia che se ne occupi uno
script.

## Casi d'uso

### Cambiare qualcosa in uso

- **Contesto:** una colonna ha il nome sbagliato, due copie del servizio girano fianco a fianco e l'app di un altro
  team legge la tabella.
- **Azione:** chiedi di rinominarla.
- **Risultato:** la prima fase in codice e migrazioni, e un piano con gli utilizzatori, le fasi, la via del ritorno, il
  responsabile e la data della rimozione. La rimozione stessa aspetta un branch suo.

### Rivedere un branch che rimuove o rinomina

- **Contesto:** un branch rinomina una colonna ed esce venerdì.
- **Azione:** chiedi di rivederlo prima del rilascio.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`. Non viene modificato nulla.

### Trovare ciò che è fatto a metà

- **Contesto:** vecchio e nuovo convivono in diversi punti e nessuno ricorda perché.
- **Azione:** chiedi che cosa è migrato a metà.
- **Risultato:** ogni modifica con la sua forma vecchia e quella nuova, la data e il responsabile quando sono scritti,
  e i punti che restano.

## Come funziona

Una modifica esce in fasi, e ognuna aspetta qualcosa che una persona può andare a vedere. Quando nient'altro usa la
vecchia forma basta un solo passo, e il piano dice come lo sai.

```mermaid
stateDiagram-v2
  accTitle: Le fasi di una migrazione sicura
  accDescr: Nella fase add la nuova forma vive accanto alla vecchia. Nella fase move gli altri utilizzatori lasciano la vecchia forma, poi la lascia il codice, una volta vista la condizione del piano. Nella fase remove la vecchia forma se ne va, quando non gira più nessuna copia precedente. Poi il piano è concluso.
  direction LR
  [*] --> add
  add --> move: funziona
  move --> remove: nessuno la usa
  remove --> done
%% ink1: remove
%% ink2: move
%% hot: move>remove
```

In `add` vivono tutte e due le forme. In `move` gli altri utilizzatori lasciano per primi la vecchia forma; quando si
vede la condizione del piano, smette di usarla anche il codice. `remove` contiene solo la rimozione. Ogni fase dice come
si torna indietro, oppure che non si può e che cosa si perde. La rimozione è un branch a sé.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Rename the column contact to email, without stopping the service.
Can we drop the old report endpoint?
Review this branch before we release it: it removes a table.
What is deprecated here, and until when?
```

## Configurazione

Il file delle impostazioni è `.eng-skills/safe-migration.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
progetto. Lo crea la prima modifica che chiedi; una review, una ricognizione o una domanda non lo creano. Il file è
committato con il progetto. Le sue chiavi stanno nel front matter YAML:

- `plans`: la cartella dei piani;
- `migrations`: la cartella o le cartelle delle migrazioni, oppure `none`;
- `base_ref`: con che cosa si confronta un branch;
- `read_by_hand`: le migrazioni che il controllo non sa leggere, e che qualcuno ha letto, constatando che non rimuovono
  nulla.

## Ingressi e uscite

- **Ingressi**: il codice, le migrazioni e i documenti e, quando il progetto li ha, `readers` in
  `.eng-skills/persistence-design.md` ed `exchanges` in `.eng-skills/integration-design.md`.
- **File delle impostazioni**: `.eng-skills/safe-migration.md`, vedi [Configurazione](#configuration).
- **Piani**: un file Markdown per ogni modifica, nella cartella che il file delle impostazioni indica, di solito
  `docs/changes`. Quelli conclusi restano, con `phase: done`.
- **Controllo**: [`planned-removals`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/references/checks.md), uno script copiato in `.eng-skills/safe-migration/change_plans.py`.
  Il passo che lo esegue in CI ti viene mostrato come diff e aggiunto quando dici di sì. Esce con 0 se è superato, 1
  se è fallito o 2 se non è stato eseguito.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/references/rules.md) da `MIG-P1` a `MIG-P7` e `MIG-K1`, e un blocco finale che uno
  script può leggere.
- **Ricognizione**: un [report fisso](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/safe-migration/references/survey.md) con `path:line` e senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e `git` per il controllo, solo libreria standard.

## Limiti

- Il controllo legge i file SQL e le migrazioni di EF Core; sugli altri tipi dice di non essere stato eseguito, finché
  un piano o il file delle impostazioni non nomina il file. Vede un branch alla volta, non che cos'altro esce nello
  stesso rilascio.
- Un piano che ha superato la sua data viene elencato e non fa fallire nulla.
- La via del ritorno la prova chi esegue la fase: la skill la chiede e non può dimostrarla.
- Provata su Spring Boot con Flyway e PostgreSQL, con due copie fianco a fianco. Le migrazioni di EF Core sono coperte
  solo dai test dello script.
- Per i dati salvati, pianifica la fine di una tabella o di una colonna che altri usano: chi la usa, le fasi, il
  responsabile e la data della rimozione. I backup, i ripristini e per quanto tempo si conservano i dati spettano a
  [`resilience`](/eng-skills/ops-skills/skills/resilience/), nel plugin `ops-skills`, che chiede anche una copia
  prima di una modifica che non si può annullare, e un rilascio che si ferma quando una migrazione fallisce a metà.
- Le strategie di rilascio e i feature flag non sono trattati.

## Skill correlate

- **Prima di questa**: [`persistence-design`](/eng-skills/skills/persistence-design/): quale database e quali tabelle;
  la sua scheda dice chi altro le legge.
- **Si affianca a**: [`integration-design`](/eng-skills/skills/integration-design/): la sua scheda dice quali sistemi si
  scambiano i dati.
- **Si affianca a**: [`api-design`](/eng-skills/skills/api-design/): trova ciò che rompe i client di una API o di un
  messaggio.
- **Si affianca a**: [`legacy-modernization`](/eng-skills/skills/legacy-modernization/): codice vecchio e nuovo i cui
  utilizzatori vengono rilasciati tutti insieme alla modifica.
- **Si affianca a**: [`resilience`](/eng-skills/ops-skills/skills/resilience/), di `ops-skills`: come si fa e si
  ripristina la copia che permette di tornare indietro.
- **Revisore**: [`project-reviewer`](/eng-skills/agents/project-reviewer/): rivede rispetto alle regole di questa skill
  in un contesto suo, in sola lettura.
