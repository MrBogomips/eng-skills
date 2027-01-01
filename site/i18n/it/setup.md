---
title: "eng-skills: che cosa fa e come si installa"
description: "Il plugin eng-skills per Claude Code: skill e agenti per il lavoro di ingegneria, e come si installa e si configura in un progetto."
source: "plugins/eng-skills/README.md"
sourceHash: "sha256:d80a803605c6a05173e5692e7abf94db6b08c46e4cfa49ef2ef5847e7691795e"
---

Un plugin per Claude Code con skill e agenti per il lavoro di ingegneria: scrittura tecnica, controllo dell'impatto
sulla documentazione, ADR (architecture decision record), progettazione delle API, progettazione delle integrazioni,
strategia di test, semplificazione del design, pipeline CI/CD, domain-driven design, conoscenza del dominio e clean
architecture, con agenti revisori indipendenti. Ogni skill porta con sé un metodo e legge le impostazioni del progetto,
così lo stesso plugin va bene per progetti con convenzioni diverse.

## Perché

I modelli scrivono senza difficoltà documentazione, note di design e pipeline, ma non secondo le convenzioni di un
progetto: nel testo pubblicato finiscono ID interni, la documentazione invecchia dopo una modifica al codice, negli ADR
non si capisce più che cosa è ancora in vigore, le pipeline diventano più lente e più costose senza che nessuno misuri
dove va il tempo, i modelli di dominio si discostano da un design all'altro. Queste skill aggiungono il metodo e i
controlli che una semplice richiesta non porta, e gli agenti revisori controllano la documentazione scritta, i registri
degli ADR e i modelli di dominio in un contesto separato, indipendente da chi li ha scritti.

## Casi d'uso

### Registrare una decisione prima che venga dimenticata

**Contesto:** Il team sta per scegliere un event store, e le ragioni stanno solo in una discussione.

**Azione:** Chiedi un ADR.

**Risultato:** Un ADR proposto nel registro del progetto, con la sua riga nell'indice. Diventa accettato solo quando
dici chi lo ha accettato e quando.

### Fermare una modifica che rompe i client

**Contesto:** Altri sistemi chiamano un servizio, e di una breaking change nessuno si accorge prima di loro.

**Azione:** Chiedi di impostare il contratto dell'API e i suoi controlli.

**Risultato:** Un contratto generato dal codice, e un controllo in CI che fallisce quando c'è una breaking change senza
una nuova versione.

### Mantenere vera la documentazione

**Contesto:** Un branch rinomina un flag che la guida utente spiega.

**Azione:** Chiedi su quale documentazione incide il branch.

**Risultato:** Un report con le sezioni da cambiare e con ciò che serve a ciascuna. Se accetti, le modifiche le fa un
agente separato.

## Come funziona

Ogni skill legge prima le scelte del progetto, e chiede solo ciò che il repository non mostra. La maggior parte delle
review va a un agente che parte dai file, non dall'opinione dell'autore, e risponde con un report fisso. I controlli che
`api-design`, `safe-migration` e `test-strategy` aggiungono vengono copiati nel progetto e girano nella sua CI senza il
plugin. Una decisione resta proposta finché una persona non la accetta.

## Che cosa contiene

- [`technical-writing`](/eng-skills/skills/technical-writing/): documentazione scritta per il pubblico che ogni testo
  raggiunge, senza lasciar trapelare gli ID di progetto.
- [`docs-impact`](/eng-skills/skills/docs-impact/): su quali sezioni della documentazione incidono le modifiche al
  codice di un branch.
- [`adr`](/eng-skills/skills/adr/): gli ADR (architecture decision record), il loro archivio e un indice generato.
- [`cicd-pipelines`](/eng-skills/skills/cicd-pipelines/): pipeline CI/CD progettate o ottimizzate per il tempo di
  risposta sulle pull request e per i minuti fatturati, misurati sulle esecuzioni del repository stesso quando ha uno
  storico. Si sta spostando in [`delivery`](/eng-skills/ops-skills/skills/delivery/), nel plugin `ops-skills`.
- [`api-design`](/eng-skills/skills/api-design/): l'API HTTP di un servizio e il suo contratto OpenAPI generato dal
  codice, protetto in CI da divergenze, breaking change e corpi di errore fuori dall'unico formato, e rivisto con un
  report fisso.
- [`integration-design`](/eng-skills/skills/integration-design/): come le parti di un sistema si scambiano i dati, con
  ogni scambio e ogni job messo per iscritto insieme a ciò che succede quando arriva tardi, si perde o si ripete.
- [`persistence-design`](/eng-skills/skills/persistence-design/): come un sistema conserva i suoi dati, messo per
  iscritto insieme a ciò che mantiene vera ogni promessa, a come i clienti restano separati e a dove leggono i report.
- [`safe-migration`](/eng-skills/skills/safe-migration/): ciò che altri usano viene cambiato o rimosso per fasi, con un
  piano per ogni modifica che dice chi rimuove la forma vecchia e quando, e un controllo in CI sulle rimozioni non
  pianificate.
- [`codebase-conventions`](/eng-skills/skills/codebase-conventions/): le convenzioni di una codebase in un'unica guida,
  ciascuna con il punto da cui copiare e con ciò che la fa rispettare, uno strumento o un lettore; un repository o più
  di uno, e la cartella di ogni parte.
- [`legacy-modernization`](/eng-skills/skills/legacy-modernization/): codice senza test cambiato a passi che si possono
  verificare: che cosa fa oggi, poi la struttura, poi il comportamento; il piano per un servizio e la review di uno
  spostamento.
- [`test-strategy`](/eng-skills/skills/test-strategy/): come testa un progetto, messo per iscritto in un solo file; test
  scritti e rivisti rispetto a quel file, e un controllo sui test saltati.
- [`design-simplifier`](/eng-skills/skills/design-simplifier/): un design messo in discussione prima di essere
  costruito, mostrando requisito per requisito che cosa lo soddisfa ancora dopo i tagli.
- [`domain-kb-write`](/eng-skills/skills/domain-kb-write/): che cosa intende il business, un file per ogni termine,
  regola, processo, attore o scelta, e dove il codice dice altro.
- [`domain-kb-read`](/eng-skills/skills/domain-kb-read/): domande sul business con risposte tratte da quella base, e la
  base confrontata con il codice.
- [`ddd-architect`](/eng-skills/skills/ddd-architect/): domain-driven design, dai bounded context agli aggregati, e
  review rispetto a un catalogo di regole DDD.
- [`clean-architecture`](/eng-skills/skills/clean-architecture/): review dell'architettura applicativa (regola delle
  dipendenze, livello applicativo, SOLID) e nuovo codice tenuto lontano dagli anti-pattern del codice vicino.

## Agenti

- [`documentation-writer`](/eng-skills/agents/documentation-writer/): svolge in un contesto suo un lavoro di
  documentazione circoscritto.
- [`documentation-reviewer`](/eng-skills/agents/documentation-reviewer/): rivede la documentazione scritta o modificata
  in modo indipendente, in sola lettura.
- [`adr-reviewer`](/eng-skills/agents/adr-reviewer/): rivede un intero registro di ADR in modo indipendente, in sola
  lettura, con un report fisso.
- [`api-reviewer`](/eng-skills/agents/api-reviewer/): rivede l'API HTTP di un servizio e il suo contratto, o ne fa la
  ricognizione, in modo indipendente, in sola lettura, con un report fisso.
- [`project-reviewer`](/eng-skills/agents/project-reviewer/): rivede un progetto rispetto alle regole della skill che lo
  invia (`integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions`, `legacy-modernization`)
  in modo indipendente, in sola lettura, con un report fisso.
- [`test-reviewer`](/eng-skills/agents/test-reviewer/): rivede i test di una modifica rispetto alla strategia del
  progetto in modo indipendente, su una copia, con un report fisso.
- [`simplicity-reviewer`](/eng-skills/agents/simplicity-reviewer/): cerca ciò di cui un design può fare a meno, in modo
  indipendente, in sola lettura, con un report fisso.
- [`ddd-reviewer`](/eng-skills/agents/ddd-reviewer/): rivede una codebase o un modulo rispetto alle regole DDD in modo
  indipendente, in sola lettura, con un report fisso.
- [`clean-architecture-reviewer`](/eng-skills/agents/clean-architecture-reviewer/): rivede una codebase o un modulo
  rispetto alle regole di clean architecture e SOLID in modo indipendente, in sola lettura, con un report fisso e note
  di mentoring.

Usano il modello della tua sessione, o quello che imposti per i subagent con `CLAUDE_CODE_SUBAGENT_MODEL`. In Claude Code
il colore di un agente dice che cosa può fare: blu legge soltanto i file, giallo esegue anche comandi, verde scrive
anche file.

## Installazione

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Installa il plugin per intero: `adr` affida le review del registro all'agente `adr-reviewer`, `api-design` affida review
e ricognizioni a `api-reviewer`, `ddd-architect` affida le review a `ddd-reviewer` e le decisioni a `adr`,
`clean-architecture` affida le review a `clean-architecture-reviewer` e offre `ddd-reviewer` sul codice con un modello
di dominio, `test-strategy` affida le review a `test-reviewer`, `design-simplifier` a `simplicity-reviewer`,
`integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions` e `legacy-modernization` a
`project-reviewer`. `docs-impact` offre `documentation-writer` e `documentation-reviewer`, che si appoggiano a
`technical-writing`. Se invece vuoi provare il plugin da un checkout, vedi
[Development](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/README.md#development).

## Avvio rapido

```text
write an ADR for the decision to use PostgreSQL as our event store
```

Ottieni un ADR proposto nel registro del progetto (`docs/adr/`, a meno che il progetto tenga gli ADR altrove), la sua
riga nell'indice del registro e `.eng-skills/adr.md`, che registra le convenzioni del registro. Se il repository non le
mostra, la skill te le chiede prima.

## Requisiti

Gli script inclusi usano solo la libreria standard di Python. «Per registrare le esecuzioni» significa che Python serve
solo per la [registrazione delle esecuzioni](#configuration), che è facoltativa.

| Skill | Modello | Python | Altri strumenti |
|---|---|---|---|
| `technical-writing` | qualsiasi | 3.9 o successivo | git, per scansionare le modifiche di un branch |
| `docs-impact` | qualsiasi | 3.9 o successivo | git 2.28 o successivo |
| `adr` | classe Opus o superiore | 3.9 o successivo | nessuno |
| `cicd-pipelines` | qualsiasi | 3.9 o successivo | la CLI di GitHub `gh`, con l'accesso effettuato, per misurare le esecuzioni |
| `api-design` | classe Sonnet o superiore | 3.10 o successivo, nel progetto e nella sua CI | git; `oasdiff`, per il controllo sulle breaking change |
| `integration-design` | classe Sonnet o superiore | 3.9 o successivo, per registrare le esecuzioni | git, per rivedere un branch |
| `persistence-design` | classe Sonnet o superiore | 3.9 o successivo, per registrare le esecuzioni | git, per rivedere un branch |
| `safe-migration` | classe Sonnet o superiore | 3.9 o successivo | git |
| `codebase-conventions` | classe Sonnet o superiore | 3.9 o successivo, per registrare le esecuzioni | git, per rivedere un branch |
| `legacy-modernization` | classe Sonnet o superiore | 3.9 o successivo, per registrare le esecuzioni | git |
| `test-strategy` | classe Sonnet o superiore | 3.9 o successivo | la toolchain del progetto, per eseguire i test; Docker, quando avviano container |
| `design-simplifier` | classe Sonnet o superiore | non serve | nessuno |
| `domain-kb-write` | classe Sonnet o superiore | non serve | nessuno |
| `domain-kb-read` | classe Sonnet o superiore | non serve | nessuno |
| `ddd-architect` | classe Sonnet o superiore | non serve | git, per vedere se un riferimento dei pattern è cambiato |
| `clean-architecture` | classe Sonnet o superiore | non serve | git, per vedere se un riferimento dei pattern è cambiato |

«Qualsiasi» significa che la skill non dichiara un minimo.

## Configurazione

Ogni skill tiene le sue impostazioni in `.eng-skills/<skill>.md` nella radice del progetto, come chiavi del front matter
YAML del file. Un progetto può indicare un altro percorso nel suo `AGENTS.md` / `CLAUDE.md`. Il file è committato con il
progetto. Che cosa crea il file dipende dalla skill:

| Skill | Il file delle impostazioni viene creato |
|---|---|
| `adr`, `api-design`, `integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions`, `legacy-modernization`, `test-strategy` | quando la skill configura il progetto, progetta o scrive; mai da una review |
| `clean-architecture`, `ddd-architect` | quando la skill progetta o scrive; prima di una review viene solo proposto |
| `cicd-pipelines` | ogni volta che manca, anche in una review |
| `domain-kb-write` | al primo uso; `domain-kb-read` legge lo stesso file e non lo crea mai |
| `technical-writing` | quando la skill scrive documentazione; non per una review, un'email o un messaggio di chat |
| `docs-impact` | quando indichi un'impostazione, o i valori predefiniti non vanno bene per il progetto |
| `design-simplifier` | solo quando chiedi di conservare le impostazioni |

File di una versione precedente:

- **Impostazioni nel corpo del file**: riscritte come front matter la prossima volta che la skill scrive, con tutti i
  valori. Una review si limita a proporlo.
- **Una sezione `## Documentation` in `AGENTS.md` o `CLAUDE.md`**, letta da `technical-writing` e `docs-impact` fino
  alla 0.14: ogni skill copia i suoi valori nel proprio file e lascia la sezione com'è. Rimuovi la sezione quando
  entrambi i file esistono, oppure non appena `technical-writing` ha il proprio, se nessuna riga della sezione serve a
  `docs-impact`.

Quando la variabile d'ambiente `HARNESS_TRACE_DIR` indica una cartella con percorso assoluto, gli script inclusi
aggiungono una riga per esecuzione a `eng-skills.jsonl` in quella cartella: il plugin e la sua versione, la skill, lo
script, l'ora di inizio, la durata e l'esito, nulla del progetto. Ogni skill che nelle sue istruzioni ha una riga su
`record_run.py` registra anche la propria esecuzione, con la modalità, se ne prevede, al posto dello script: tutte
tranne `ddd-architect`, `clean-architecture`, `design-simplifier`, `domain-kb-write` e `domain-kb-read`. Senza la
variabile non viene scritto nulla.

## Limiti

- I revisori giudicano leggendo e non eseguono il progetto. Solo `test-reviewer` ne esegue i test, su una copia.
- `api-design` copre REST con OpenAPI in JSON, e i messaggi in JSON. `cicd-pipelines` misura le esecuzioni solo su
  GitHub.
- Gli schemi di codice di `api-design`, `clean-architecture` e `ddd-architect` sono per .NET; sugli altri stack le skill
  seguono il contratto di ciascun pattern.

Il README di ogni skill elenca i propri limiti.

Il plugin segue [il metodo comune ai quattro plugin](/eng-skills/method/); [un'API, dalla richiesta alla
decisione](/eng-skills/story/) lo mostra al lavoro. Questa pagina viene dal
[README](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/README.md) del plugin.
