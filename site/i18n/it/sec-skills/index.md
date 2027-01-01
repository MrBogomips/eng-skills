---
title: "sec-skills: che cosa fa e come si installa"
description: "Il plugin sec-skills per Claude Code: controllo degli accessi, protezione dei dati, modello delle minacce e supply chain, con controlli in CI."
source: "plugins/sec-skills/README.md"
sourceHash: "sha256:c6a36fbf02244f7f29720b695146d54d3a3e3ca15157c497b7c4418df0e70355"
---

Un plugin per Claude Code per le scelte tecniche di sicurezza di un prodotto software: controllo degli accessi,
protezione dei dati, modello delle minacce e supply chain, con controlli che girano nella CI del progetto e un
agente revisore indipendente.

## Perché

Un modello capace, se glielo chiedi, trova la maggior parte dei difetti nel controllo degli accessi e nei dati
personali, ma ogni review ha le sue sezioni e la sua scala, e ogni configurazione iniziale si scrive il suo strumento di
controllo. Quello che continua a passare inosservato è un permesso che nessuno testa, un cambio di chi lo detiene, un
campo che riguarda persone e che nessuno ha classificato, una nuova via d'ingresso di cui il modello delle minacce non
ha mai saputo nulla, o un pacchetto da una nuova fonte. Queste skill danno regole e gravità fisse, piccoli script che il
progetto esegue in CI senza il plugin, report che si aprono con ciò che non coprono, e un revisore che non vede mai la
valutazione dell'autore.

## Casi d'uso

### Fermare un endpoint che nessuno ha protetto

**Contesto:** Il tuo servizio cresce, e un nuovo endpoint può andare in produzione senza alcun permesso.

**Azione:** Chiedi che ogni endpoint dica chi può chiamarlo, e che la CI fallisca quando uno non lo dice.

**Risultato:** Un permesso su ogni operazione, un test in cui ogni permesso viene negato, e un elenco committato di chi
può chiamare che cosa.

### Sapere quali dati personali conservi

**Contesto:** Nessuno sa dire quali campi riguardano persone, né quando vengono cancellati.

**Azione:** Chiedi quali dati personali memorizza il servizio, e dove vanno.

**Risultato:** Una descrizione di ciò che viene memorizzato, inviato e cancellato, senza cambiare nulla. Se lo chiedi,
un censimento che la CI controlla.

### Avere un secondo parere prima di un rilascio

**Contesto:** Il codice è stato scritto con un agente, e lo stesso agente dice che va bene.

**Azione:** Chiedi una review del controllo degli accessi, dei dati personali o del modello delle minacce.

**Risultato:** Un report di un agente che non ha visto la valutazione dell'autore, con gravità fisse e le righe da
correggere.

## Come funziona

Uno script controlla ciò che si può leggere dai file, in CI, senza il plugin. L'agente revisore giudica il resto, per
esempio se un test dimostra ciò che dichiara. Permessi, tempi di conservazione, fonti dei pacchetti e rischi accettati
restano a una persona: a una regola si fa eccezione solo con una decisione che qualcuno ha accettato, e la skill può
soltanto proporne una.

Gli script di controllo sono una copia nel tuo progetto: non seguono un aggiornamento del plugin finché non lasci che la
skill li copi di nuovo.

## Che cosa contiene

| Skill | Che cosa fa |
|---|---|
| [`access-control`](/eng-skills/sec-skills/skills/access-control/) | Dichiara chi può chiamare ogni operazione, tiene l'inventario e i test, e li rivede |
| [`data-protection`](/eng-skills/sec-skills/skills/data-protection/) | Registra quali dati personali vengono memorizzati, quanto sono sensibili, per quanto restano e dove vanno |
| [`threat-modeling`](/eng-skills/sec-skills/skills/threat-modeling/) | Tiene in un solo file dove entrano i dati esterni, che cosa potrebbe andare storto, che cosa lo impedisce e quali rischi sono stati accettati |
| [`supply-chain`](/eng-skills/sec-skills/skills/supply-chain/) | Controlla i pacchetti di un progetto NuGet, Maven o Gradle: versioni, fonti e vulnerabilità segnalate |

## Agenti

- [`security-design-reviewer`](/eng-skills/sec-skills/agents/security-design-reviewer/): rivede un progetto rispetto
  alle regole di `access-control`, `data-protection` o `threat-modeling`, in modo indipendente, in sola lettura, con un
  report fisso. Non copre `supply-chain`.

Usa Opus, qualunque sia il modello della tua sessione, perché un rilievo mancato costa caro. In Claude Code è blu, il
colore degli agenti che leggono soltanto i file.

## Installazione

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install sec-skills@mrbogomips
```

**Skill installabili da sole: no, solo il plugin.** Tutte le skill tranne `supply-chain` affidano le loro review
all'agente `security-design-reviewer`.

## Avvio rapido

```text
which operations does this service expose, and who can call each one?
```

Ottieni una riga per operazione, con il suo `path:line`, il permesso che richiede e i ruoli che lo hanno, dopo una
sezione su ciò che la ricognizione non copre. Nel progetto non cambia nulla.

## Requisiti

- Python 3.9 o successivo per gli script inclusi (solo libreria standard) e, in un checkout git, git. Per conto loro non
  usano la rete; uno strumento o un test che indichi nelle impostazioni può farlo.
- Un modello di classe Sonnet o superiore.
- `access-control` legge progetti .NET e Spring, `supply-chain` progetti NuGet, Maven e Gradle; `threat-modeling`
  funziona su qualsiasi stack, e `data-protection` su qualsiasi livello dati con un test che adatti tu. Il README di
  ogni skill dice di più.

## Configurazione

Ogni skill tiene le sue impostazioni in `.sec-skills/<skill>.md` nella radice del progetto, nel front matter YAML, e i
suoi script in `.sec-skills/scripts/`, così la CI non ha bisogno del plugin. Li crea la configurazione iniziale; una
ricognizione o una review no. Una riga dell'`AGENTS.md` del progetto può spostare il file delle impostazioni. Il file è
committato con il progetto. Il README della skill ne elenca le impostazioni.

**Dopo un aggiornamento del plugin, lascia che la skill copi di nuovo gli script di tutte le skill che usi.** Hanno uno
script in comune, e script di release diverse rispondono `not run`.

Ogni controllo dice com'è finito con il suo codice di uscita:

| Codice di uscita | Stampa | Significato |
|---|---|---|
| 0 | `no findings on the rules verified` | il controllo è stato eseguito e non ha trovato nulla sulle sue regole |
| 1 | `failed` | almeno un rilievo che nessuna decisione accettata ammette |
| 2 | `not run: <reason>` | il controllo non ha verificato nulla, per esempio perché manca il file delle impostazioni: non leggerlo mai come pulito |

Quando la variabile d'ambiente `HARNESS_TRACE_DIR` indica una cartella con percorso assoluto, gli script aggiungono una
riga per esecuzione a `sec-skills.jsonl` in quella cartella: nomi, tempi ed esito, nulla del progetto. Senza la
variabile non scrivono alcuna traccia.

## Limiti

Il plugin aiuta a decidere e a verificare scelte tecniche. Non esegue penetration test e non ha dati propri sulle
vulnerabilità: si affida allo strumento che il progetto sceglie oppure, se glielo chiedi per una singola verifica, a un
database pubblico. Non gestisce incidenti, non guida negli obblighi di legge e non garantisce la conformità ad alcuna
normativa. Nessun report dice che un progetto è sicuro: dice quali regole sono state verificate e che cosa è stato
trovato.

Il plugin segue [il metodo comune ai quattro plugin](/eng-skills/method/); [un'API, dalla richiesta alla
decisione](/eng-skills/story/) lo mostra al lavoro. Questa pagina viene dal
[README](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/README.md) del plugin.
