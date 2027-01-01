---
title: "ops-skills: che cosa fa e come si installa"
description: "Il plugin ops-skills per Claude Code: sette skill per piattaforma e operations, con le decisioni in un file e controlli che le confrontano con il repository."
source: "plugins/ops-skills/README.md"
sourceHash: "sha256:f3875b731ee2758b58343ae8624042b3cc926b8a02428ca81993e77f1b9cba48"
---

Un plugin per Claude Code per il lavoro di piattaforma e di operations: come le modifiche vengono costruite, approvate e
promosse, che cosa mostrano i servizi in esecuzione, dove girano e quanto costa, che cosa succede quando qualcosa si
guasta, come una nuova versione arriva ai suoi utenti, che cosa trova chi viene svegliato da un allarme, e quanto deve
essere veloce il sistema. Ogni skill registra le decisioni del progetto in un solo file e porta controlli che
confrontano il repository con quel file.

## Perché

Se gli chiedi di impostare una pipeline, degli obiettivi di servizio o dei backup, un modello lo fa bene, ma ogni volta
registra le decisioni in un posto e in una forma diversi. Più tardi nessuno si accorge che una protezione non è mai
stata attivata, che un nuovo servizio non ha un limite di tempo, che nessuna copia è mai stata ripristinata, o che
nessuno ha provato il ritorno alla versione precedente. Queste skill tengono le decisioni in un solo posto, in una forma
che uno script sa leggere, e le controllano in CI. Le review seguono regole fisse con gravità fisse, così due review si
possono confrontare.

## Casi d'uso

### Sapere se un estraneo può entrare

**Contesto:** Il repository è pubblico, e i suoi workflow custodiscono dei token.

**Azione:** Chiedi se qualcuno da fuori può attaccarti passando da lì.

**Risultato:** Rilievi con una gravità fissa, il punto e la correzione. Nel progetto non cambia nulla.

### Prevenire il prossimo fermo

**Contesto:** Un servizio che il sistema chiama era fermo, e con lui si è fermato tutto.

**Azione:** Chiedi di fare in modo che non succeda più.

**Risultato:** Il codice riparato e testato contro una dipendenza lenta o guasta, e la descrizione scritta di ciò che
succede quando si ferma ciascuna delle altre.

### Far uscire una versione rischiosa

**Contesto:** La prossima versione cambia qualcosa che usano tutti, e un rilascio passato ha fermato il servizio.

**Azione:** Chiedi di decidere come farla uscire.

**Risultato:** Script che procedono a passi e si fermano al primo errore, un piano, e un controllo che fallisce finché
una persona non ha provato il ritorno alla versione precedente.

## Come funziona

Tutte le skill lavorano allo stesso modo. Chiedi una modifica, una review o una descrizione:

- **Una modifica** registra le scelte nel file delle impostazioni della skill, fa il lavoro e copia nel progetto uno
  script di controllo, che lì gira senza il plugin. `performance-engineering` copia il suo script solo quando il
  progetto non ha uno strumento di misura, e `environments` solo quando cambia un'impostazione, un segreto o un ambiente.
- **Una review** va a un agente separato, che applica regole fisse con gravità fisse e non scrive nulla nel progetto.
- **Una descrizione** dice come stanno le cose, con `path:line`, e non giudica.

Alcuni controlli falliscono di proposito finché una persona non ha fatto qualcosa che nessuno script può fare, come
ripristinare una copia vera, provare il ritorno alla versione precedente o mandare una chiamata di prova a chi è
reperibile.

## Che cosa contiene

| Skill | Che cosa fa |
|---|---|
| [`delivery`](/eng-skills/ops-skills/skills/delivery/) | Pipeline CI/CD, branch e approvazioni, e i modi in cui un estraneo può attaccare i workflow |
| [`observability`](/eng-skills/ops-skills/skills/observability/) | Log, richieste che si possono seguire da un servizio all'altro, metriche e obiettivi di servizio |
| [`environments`](/eng-skills/ops-skills/skills/environments/) | Dove gira il sistema, quanto costa e le impostazioni che ogni ambiente dà ai servizi |
| [`resilience`](/eng-skills/ops-skills/skills/resilience/) | Che cosa succede quando una dipendenza si ferma, e come i dati vengono copiati, ripristinati e cancellati |
| [`release-rollout`](/eng-skills/ops-skills/skills/release-rollout/) | Chi riceve per primo una nuova versione, che cosa la ferma, come la si ritira, e quali feature flag esistono e fino a quando |
| [`incident-readiness`](/eng-skills/ops-skills/skills/incident-readiness/) | Il runbook di ogni allarme che sveglia qualcuno, quando è stato provato l'ultima volta, e che cosa è stato promesso dopo un incidente |
| [`performance-engineering`](/eng-skills/ops-skills/skills/performance-engineering/) | Quanto deve essere veloce ogni cosa, misurato sotto un carico realistico, e se una differenza è un rallentamento o solo rumore |

## Agenti

- [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede uno dei sette temi in modo
  indipendente, in sola lettura, con un report fisso.

Usa il modello della tua sessione, o quello che imposti per i subagent con `CLAUDE_CODE_SUBAGENT_MODEL`. In Claude Code è
giallo, il colore degli agenti che leggono file ed eseguono comandi.

## Installazione

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install ops-skills@mrbogomips
```

**Skill installabili da sole: no, solo il plugin.** Le sette skill affidano le loro review a `delivery-reviewer`.

## Avvio rapido

```text
how do we branch today, what is protected and who approves?
```

Ottieni una descrizione dei branch, di ciò che gira su ciascuno, e delle protezioni e delle approvazioni che è stato
possibile leggere, senza che nel repository cambi nulla.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo, e PyYAML per i controlli.
- Per `delivery`, la CLI di GitHub `gh`, con l'accesso effettuato, per misurare le esecuzioni e confrontare le
  protezioni; il suo README dice che cosa funziona senza.

## Configurazione

Ogni skill tiene le sue impostazioni in `.ops-skills/<skill>.md` nella radice del progetto, nel front matter YAML. La
skill crea il file quando progetta o cambia qualcosa e il file non c'è. Una review non lo crea, e nemmeno una
descrizione: quelle di `delivery` e `observability` possono proporlo, e lo scrivono solo se sei d'accordo. Il file è
committato con il progetto. Il README della skill ne elenca le chiavi.

## Limiti

- Le skill preparano e una persona agisce: non rilasciano, non ripristinano una copia vera, non chiamano chi è
  reperibile e non cambiano le impostazioni su GitHub o in un account cloud.
- I controlli confrontano il repository con ciò che è stato dichiarato. Se il sistema in esecuzione fa lo stesso, lo
  dicono la review, i test e le prove.
- I controlli che leggono il codice dei servizi conoscono C# e Java. La ricerca dei feature flag legge sedici linguaggi.
  Per il resto, il README di ogni skill dice che cosa viene elencato a mano.
- Le misure e i controlli di `delivery` funzionano solo su GitHub.
- Nessuna skill gestisce un incidente in corso, né trova perché una singola esecuzione della pipeline è fallita.

## Tracce di esecuzione

Quando la variabile d'ambiente `HARNESS_TRACE_DIR` contiene il percorso assoluto di una cartella, gli script inclusi
aggiungono un evento per esecuzione a `ops-skills.jsonl` in quella cartella: plugin, versione, skill, script, inizio,
durata ed esito, e nulla del progetto. Ogni skill aggiunge un evento per la propria esecuzione, con la sua modalità, per
esempio `review`, al posto dello script. Se la variabile non è impostata, o contiene un percorso relativo, non viene
scritto nulla.

Il plugin segue [il metodo comune ai quattro plugin](/eng-skills/method/); [un'API, dalla richiesta alla
decisione](/eng-skills/story/) lo mostra al lavoro. Questa pagina viene dal
[README](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/README.md) del plugin.
